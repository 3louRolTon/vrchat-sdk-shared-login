using System;
using System.Runtime.InteropServices;

namespace Veole.SharedVrcSession
{
    // libsecret owns encryption and keyring access; no password/token files or subprocess arguments.
    internal static class SecretStore
    {
        private const string Lib = "libsecret-1.so.0";
        private const string App = "dev.veole.shared-vrc-session";
        private static readonly object Gate = new object();
        [DllImport(Lib, CallingConvention=CallingConvention.Cdecl)]
        private static extern IntPtr secret_schema_new(string name, int flags, string attribute, int type, IntPtr end);
        [DllImport(Lib, CallingConvention=CallingConvention.Cdecl)]
        private static extern void secret_schema_unref(IntPtr schema);
        [DllImport(Lib, CallingConvention=CallingConvention.Cdecl)]
        private static extern IntPtr secret_password_lookup_sync(IntPtr schema, IntPtr cancel, out IntPtr error, string attribute, string value, IntPtr end);
        [DllImport(Lib, CallingConvention=CallingConvention.Cdecl)]
        private static extern int secret_password_store_sync(IntPtr schema, string collection, string label, string password, IntPtr cancel, out IntPtr error, string attribute, string value, IntPtr end);
        [DllImport(Lib, CallingConvention=CallingConvention.Cdecl)]
        private static extern int secret_password_clear_sync(IntPtr schema, IntPtr cancel, out IntPtr error, string attribute, string value, IntPtr end);
        [DllImport(Lib, CallingConvention=CallingConvention.Cdecl)]
        private static extern void secret_password_free(IntPtr password);
        [DllImport("libglib-2.0.so.0", CallingConvention=CallingConvention.Cdecl)]
        private static extern void g_error_free(IntPtr error);

        private static T Access<T>(Func<IntPtr,T> action)
        {
            lock (Gate)
            {
                var schema = secret_schema_new(App, 0, "application", 0, IntPtr.Zero);
                if (schema == IntPtr.Zero) throw new InvalidOperationException("Cannot create Secret Service schema.");
                try { return action(schema); }
                finally { secret_schema_unref(schema); }
            }
        }
        private static void Check(IntPtr error)
        {
            if (error == IntPtr.Zero) return;
            g_error_free(error);
            // Do not forward native error details into Unity logs.
            throw new InvalidOperationException("Secret Service is unavailable or the keyring is locked.");
        }
        internal static string Read()
        {
            return Access(schema => {
                IntPtr error;
                var value = secret_password_lookup_sync(schema, IntPtr.Zero, out error, "application", App, IntPtr.Zero);
                try { Check(error); return value == IntPtr.Zero ? null : Marshal.PtrToStringAnsi(value); }
                finally { if (value != IntPtr.Zero) secret_password_free(value); }
            });
        }
        internal static void Write(string value)
        {
            Access(schema => {
                IntPtr error;
                var ok = secret_password_store_sync(schema, "default", "VRChat SDK shared session (Veole)", value, IntPtr.Zero, out error, "application", App, IntPtr.Zero);
                Check(error);
                if (ok == 0) throw new InvalidOperationException("Secret Service did not save the session.");
                return true;
            });
        }
        internal static void Delete()
        {
            Access(schema => {
                IntPtr error;
                secret_password_clear_sync(schema, IntPtr.Zero, out error, "application", App, IntPtr.Zero);
                Check(error); return true;
            });
        }
    }
}
