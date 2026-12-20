#!/usr/bin/env python3
"""Exercise account-preservation and async restore paths with SDK/editor test doubles."""
from pathlib import Path
import subprocess, tempfile
root=Path(__file__).resolve().parent.parent
from test_support import compile_csharp, run_csharp
stubs=r"""
using System;
using System.Collections.Generic;
using System.Threading;
namespace UnityEngine {
 public enum RuntimePlatform { LinuxEditor }
 public static class Application { public static RuntimePlatform platform=RuntimePlatform.LinuxEditor; }
 public class Debug { public static void Log(object x){} public static void LogWarning(object x){} }
 public class JsonUtility {
  public static T FromJson<T>(string json) { return (T)(object)new Veole.SharedVrcSession.Session {humanName="test-user",providerId="test-id",provider="vrchat",auth=json=="valid"?"test-only-secret":null,twoFactor="test-only-2fa"}; }
  public static string ToJson(object value) { var s=(Veole.SharedVrcSession.Session)value;return s.auth+":"+s.twoFactor; }
 }
}
namespace UnityEditor {
 [AttributeUsage(AttributeTargets.Class)] public class InitializeOnLoadAttribute:Attribute {}
 [AttributeUsage(AttributeTargets.Method)] public class MenuItem:Attribute { public MenuItem(string p){} }
 public static class EditorPrefs {
  static Dictionary<string,bool> values=new Dictionary<string,bool>();
  public static bool GetBool(string k,bool d){bool v;return values.TryGetValue(k,out v)?v:d;}
  public static void SetBool(string k,bool v){values[k]=v;}
 }
 public static class SessionState { public static bool attempted; public static bool GetBool(string k,bool d){return attempted;} public static void SetBool(string k,bool v){attempted=v;} }
 public static class EditorApplication {
  public static Action delayCall,update;
  public static bool isCompiling,isUpdating,isPlayingOrWillChangePlaymode;
  public static double timeSinceStartup;
  public static int menus;
  public static bool ExecuteMenuItem(string p){menus++;return true;}
 }
}
namespace VRC.Core {
 public enum ApiServerEnvironment {Release,Dev}
 public class APIUser {public static bool IsLoggedIn;public static APIUser CurrentUser;}
 public static class ApiCredentials {
  public static bool loaded;public static int sets;public static string second="test-only-2fa";
  public static bool Load(){return loaded;}public static bool IsLoaded(){return loaded;}
  public static void Set(string h,string i,string p,string a,string t){sets++;loaded=true;}
  public static string GetAuthToken(){return "test-only-secret";}
  public static string GetHumanName(){return "test-user";}
  public static string GetAuthTokenProviderUserId(){return "test-id";}
  public static string GetAuthTokenProvider(){return "vrchat";}
  public static string GetTwoFactorAuthToken(){return second;}
 }
}
public class VRCSdkControlPanel { public static VRC.Core.ApiServerEnvironment ApiEnvironment;private static bool isInitialized; }
namespace Veole.SharedVrcSession {
 internal static class SecretStore {
  public static int reads,writes;public static string value="valid";public static bool fail;
  public static ManualResetEvent gate=new ManualResetEvent(true);
  public static string Read(){Interlocked.Increment(ref reads);gate.WaitOne();if(fail)throw new Exception();return value;}
  public static void Write(string v){Interlocked.Increment(ref writes);value=v;}
  public static void Delete(){value=null;}
 }
 public class Scenario {
  const string Key="Veole.SharedVrcSession.Enabled";
  static void Assert(bool ok,string what){if(!ok)throw new Exception(what);}
  static void Pump(){for(int i=0;i<35;i++){UnityEditor.EditorApplication.timeSinceStartup+=4;UnityEditor.EditorApplication.update();Thread.Sleep(5);}}
  public static int Main(string[] args){
   try {
    string test=args[0];
    if(test=="existing")VRC.Core.ApiCredentials.loaded=true;
    if(test=="disabled")UnityEditor.EditorPrefs.SetBool(Key,false);
    if(test=="staging")VRCSdkControlPanel.ApiEnvironment=VRC.Core.ApiServerEnvironment.Dev;
    if(test=="invalid")SecretStore.value="invalid";
    if(test=="keyring-error")SecretStore.fail=true;
    if(test=="disable-race"||test=="local-race")SecretStore.gate.Reset();
    SharedSession.Status();UnityEditor.EditorApplication.delayCall();
    if(test=="disable-race"){SharedSession.Disable();SecretStore.gate.Set();}
    if(test=="local-race"){VRC.Core.ApiCredentials.loaded=true;SecretStore.gate.Set();}
    Pump();
    if(test=="existing"||test=="disabled"||test=="staging")Assert(SecretStore.reads==0 && VRC.Core.ApiCredentials.sets==0,"unexpected read/restore");
    else if(test=="invalid"||test=="keyring-error"||test=="disable-race"||test=="local-race")Assert(VRC.Core.ApiCredentials.sets==0,"overwrote local/disabled/invalid session");
    else {
     Assert(VRC.Core.ApiCredentials.sets==1,"did not restore exactly once");
     VRC.Core.APIUser.IsLoggedIn=true;VRC.Core.APIUser.CurrentUser=new VRC.Core.APIUser();Pump();
     Assert(SecretStore.writes==1,"did not save verified session exactly once");
     VRC.Core.ApiCredentials.second="updated-test-2fa";Pump();
     Assert(SecretStore.writes==2,"did not save changed 2FA cookie");
     VRC.Core.APIUser.IsLoggedIn=false;VRC.Core.ApiCredentials.loaded=false;Pump();
     Assert(!UnityEditor.EditorPrefs.GetBool(Key,true),"sharing remained enabled after logout");
     Assert(VRC.Core.ApiCredentials.sets==1,"automatically undid logout");
    }
    Console.WriteLine("PASS: "+test);return 0;
   }catch(Exception e){Console.WriteLine("FAIL: "+e.Message);return 1;}
  }
 }
}
"""
with tempfile.TemporaryDirectory(prefix='vrc-session-behavior-') as folder:
    folder=Path(folder)
    (folder/'Stubs.cs').write_text(stubs)
    target=folder/'Scenarios.exe'
    compile_csharp(target, [folder/'Stubs.cs', root/'Editor/SharedSession.cs'])
    for case in ['restore-refresh-logout','existing','disabled','staging','invalid','keyring-error','disable-race','local-race']:
        run_csharp(target, case, timeout=10)
