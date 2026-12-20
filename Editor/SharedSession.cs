using System;
using System.Reflection;
using System.Threading.Tasks;
using UnityEditor;
using UnityEngine;
using VRC.Core;

namespace Veole.SharedVrcSession
{
    [Serializable]
    internal sealed class Session
    {
        public int version = 1;
        public string humanName, providerId, provider, auth, twoFactor;
        public bool Valid => version == 1 && provider == "vrchat" && !string.IsNullOrEmpty(auth)
            && !string.IsNullOrEmpty(humanName) && !string.IsNullOrEmpty(providerId);
    }

    [InitializeOnLoad]
    public static class SharedSession
    {
        private const string EnabledKey = "Veole.SharedVrcSession.Enabled";
        private const string AttemptedKey = "Veole.SharedVrcSession.Attempted";
        private static Task<string> read;
        private static Task write;
        private static string savedSession, pendingSession;
        private static double nextPoll;
        private static bool failed, wasLoggedIn;
        static SharedSession()
        {
            if (Application.platform != RuntimePlatform.LinuxEditor) return;
            EditorApplication.delayCall += Start;
            EditorApplication.update += Tick;
        }
        private static bool Enabled => EditorPrefs.GetBool(EnabledKey, true);
        private static void Start()
        {
            if (!Enabled || VRCSdkControlPanel.ApiEnvironment != ApiServerEnvironment.Release || SessionState.GetBool(AttemptedKey, false)) return;
            SessionState.SetBool(AttemptedKey, true);
            try
            {
                // A project's own account always wins over the shared one.
                if (APIUser.IsLoggedIn || ApiCredentials.Load()) return;
                read = Task.Run(() => SecretStore.Read());
            }
            catch { Fail(); }
        }
        private static void Tick()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating || EditorApplication.isPlayingOrWillChangePlaymode) return;
            if (read != null && read.IsCompleted)
            {
                var done = read; read = null;
                if (done.IsFaulted) { Fail(); return; }
                if (Enabled && VRCSdkControlPanel.ApiEnvironment == ApiServerEnvironment.Release && !string.IsNullOrEmpty(done.Result))
                {
                    try
                    {
                        var session = JsonUtility.FromJson<Session>(done.Result);
                        if (session == null || !session.Valid) { Fail(); return; }
                        if (!APIUser.IsLoggedIn && !ApiCredentials.Load())
                        {
                            ApiCredentials.Set(session.humanName, session.providerId, session.provider, session.auth, session.twoFactor);
                            // Let the SDK validate the cookies and run its normal login callbacks.
                            // SDK 3.10.6 caches initialization even when it found no credentials.
                            var field = typeof(VRCSdkControlPanel).GetField("isInitialized", BindingFlags.Static | BindingFlags.NonPublic);
                            if (field != null) field.SetValue(null, false);
                            EditorApplication.ExecuteMenuItem("VRChat SDK/Show Control Panel");
                            Debug.Log("[Shared VRChat Session] Session restored; SDK will verify it. If rejected, sign in normally.");
                        }
                    }
                    catch { Fail(); }
                }
            }
            if (write != null && write.IsCompleted)
            {
                if (write.IsFaulted) Fail();
                else { savedSession = pendingSession; Debug.Log("[Shared VRChat Session] Verified session saved in the system keyring."); }
                write = null; pendingSession = null;
            }
            if (EditorApplication.timeSinceStartup < nextPoll) return;
            nextPoll = EditorApplication.timeSinceStartup + 3;
            try
            {
                bool loggedIn = APIUser.IsLoggedIn;
                bool previousLogin = wasLoggedIn;
                wasLoggedIn = loggedIn;
                // Do not automatically undo an explicit SDK logout, including after editor restart.
                if (previousLogin && !loggedIn && !ApiCredentials.IsLoaded())
                {
                    EditorPrefs.SetBool(EnabledKey, false);
                    Debug.Log("[Shared VRChat Session] Sharing disabled after SDK logout. Enable it again from Tools/VRChat Session.");
                }
                if (!Enabled || failed || write != null || !loggedIn || APIUser.CurrentUser == null) return;
                if (VRCSdkControlPanel.ApiEnvironment != ApiServerEnvironment.Release) return;
                var auth = ApiCredentials.GetAuthToken();
                if (string.IsNullOrEmpty(auth)) return;
                var session = new Session {
                    humanName = ApiCredentials.GetHumanName(), providerId = ApiCredentials.GetAuthTokenProviderUserId(),
                    provider = ApiCredentials.GetAuthTokenProvider(), auth = auth,
                    twoFactor = ApiCredentials.GetTwoFactorAuthToken()
                };
                if (!session.Valid) return;
                var json = JsonUtility.ToJson(session);
                if (json == savedSession) return;
                pendingSession = json;
                write = Task.Run(() => SecretStore.Write(json));
            }
            catch { Fail(); }
        }
        private static void Fail()
        {
            failed = true;
            Debug.LogWarning("[Shared VRChat Session] Sharing unavailable. Check the system keyring, then use Tools/VRChat Session/Enable and Retry. Normal SDK login remains available.");
        }
        [MenuItem("Tools/VRChat Session/Enable and Retry")]
        public static void Enable()
        {
            EditorPrefs.SetBool(EnabledKey, true); failed = false; savedSession = null;
            SessionState.SetBool(AttemptedKey, false); Start();
            EditorApplication.ExecuteMenuItem("VRChat SDK/Show Control Panel");
        }
        [MenuItem("Tools/VRChat Session/Disable Sharing")]
        public static void Disable() { EditorPrefs.SetBool(EnabledKey, false); }
        [MenuItem("Tools/VRChat Session/Forget Shared Session")]
        public static async void Forget()
        {
            Disable();
            try
            {
                if (write != null) await write;
                await Task.Run(() => SecretStore.Delete());
                Debug.Log("[Shared VRChat Session] Shared copy removed. Existing SDK logins are unchanged.");
            }
            catch { Fail(); }
        }
        [MenuItem("Tools/VRChat Session/Show Status")]
        public static void Status()
        {
            Debug.Log("[Shared VRChat Session] enabled=" + Enabled + "; SDK logged in=" + APIUser.IsLoggedIn
                + "; local credentials=" + ApiCredentials.IsLoaded()
                + "; keyring operation=" + (read != null || write != null) + "; error=" + failed);
        }
        // Entry point for Unity -executeMethod, does not expose credentials.
        public static void OpenSdk() { EditorApplication.ExecuteMenuItem("VRChat SDK/Show Control Panel"); }
    }
}
