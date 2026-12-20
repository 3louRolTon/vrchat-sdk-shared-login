#!/usr/bin/env python3
"""Round trip in a distinct temporary keyring item; never touches real VRChat sessions."""
from pathlib import Path
import subprocess, tempfile, uuid
root=Path(__file__).resolve().parent.parent
from test_support import compile_csharp, run_csharp
with tempfile.TemporaryDirectory(prefix='vrc-keyring-test-') as folder:
    folder=Path(folder)
    source=(root/'Editor/SecretStore.cs').read_text().replace('dev.veole.shared-vrc-session','dev.veole.shared-vrc-session.test.'+uuid.uuid4().hex)
    (folder/'SecretStore.cs').write_text(source)
    (folder/'Smoke.cs').write_text('''using System;
namespace Veole.SharedVrcSession {
class Smoke {
static int Main() {
try {
if (SecretStore.Read()!=null) throw new Exception("Test item unexpectedly exists");
string value="test-only-"+Guid.NewGuid().ToString();
SecretStore.Write(value);
if (SecretStore.Read()!=value) throw new Exception("Keyring round trip mismatch");
SecretStore.Delete();
if (SecretStore.Read()!=null) throw new Exception("Keyring delete failed");
Console.WriteLine("PASS: isolated libsecret store, lookup, clear, missing item");
return 0;
} catch (Exception e) { Console.WriteLine("FAIL: "+e.GetType().Name); return 1; }
finally { SecretStore.Delete(); }
}
}}
''')
    compile_csharp(folder/'Smoke.exe', [folder/'SecretStore.cs', folder/'Smoke.cs'])
    run_csharp(folder/'Smoke.exe', timeout=45)
