using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Windows.Forms;

namespace LimbumCompilerDesktop
{
    static class Program
    {
        private static bool IsCompilerHealthy(int port)
        {
            try
            {
                HttpWebRequest req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + port + "/api/health");
                req.Timeout = 450;
                using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
                {
                    using (StreamReader sr = new StreamReader(resp.GetResponseStream()))
                    {
                        string body = sr.ReadToEnd();
                        return resp.StatusCode == HttpStatusCode.OK && body.Contains("lmp");
                    }
                }
            }
            catch
            {
                return false;
            }
        }

        private static int FindAvailablePort(int preferred)
        {
            try
            {
                TcpListener l = new TcpListener(IPAddress.Loopback, preferred);
                l.Start();
                l.Stop();
                return preferred;
            }
            catch
            {
                TcpListener l = new TcpListener(IPAddress.Loopback, 0);
                l.Start();
                int port = ((IPEndPoint)l.LocalEndpoint).Port;
                l.Stop();
                return port;
            }
        }

        private static string FindPythonExe(string appDir)
        {
            string venvPythonw = Path.Combine(appDir, ".venv", "Scripts", "pythonw.exe");
            if (File.Exists(venvPythonw)) return venvPythonw;

            string venvPython = Path.Combine(appDir, ".venv", "Scripts", "python.exe");
            if (File.Exists(venvPython)) return venvPython;

            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string py314w = Path.Combine(localApp, "Python", "pythoncore-3.14-64", "pythonw.exe");
            if (File.Exists(py314w)) return py314w;

            string py314 = Path.Combine(localApp, "Python", "pythoncore-3.14-64", "python.exe");
            if (File.Exists(py314)) return py314;

            return "pythonw.exe";
        }

        private static string FindAppHostBrowser()
        {
            string[] candidates = new string[]
            {
                @"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Google\Chrome\Application\chrome.exe",
                @"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
            };
            foreach (string c in candidates)
            {
                if (File.Exists(c)) return c;
            }
            return null;
        }

        [STAThread]
        static void Main()
        {
            string appDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\', '/');
            int port = 8080;
            Process backendProc = null;

            if (!IsCompilerHealthy(port))
            {
                port = FindAvailablePort(8080);
                string pyExe = FindPythonExe(appDir);

                ProcessStartInfo psi = new ProcessStartInfo();
                psi.FileName = pyExe;
                psi.Arguments = "-m limbum_compiler --serve --host 127.0.0.1 --port " + port;
                psi.WorkingDirectory = appDir;
                psi.UseShellExecute = false;
                psi.CreateNoWindow = true;
                psi.EnvironmentVariables["PYTHONPATH"] = appDir;

                try
                {
                    backendProc = Process.Start(psi);
                }
                catch (Exception ex)
                {
                    MessageBox.Show(
                        "Failed to start Limbum Compiler Python engine:\n" + ex.Message,
                        "Limbum Compiler Studio",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );
                    return;
                }

                // Wait up to 6 seconds for local compiler HTTP engine to become healthy
                for (int attempt = 0; attempt < 40; attempt++)
                {
                    if (IsCompilerHealthy(port)) break;
                    Thread.Sleep(150);
                }
            }

            string url = "http://127.0.0.1:" + port;
            string browserExe = FindAppHostBrowser();

            if (browserExe != null)
            {
                string profileDir = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "LimbumCompilerStudio",
                    "AppWindowProfile"
                );
                Directory.CreateDirectory(profileDir);

                ProcessStartInfo uiPsi = new ProcessStartInfo();
                uiPsi.FileName = browserExe;
                uiPsi.Arguments = string.Format(
                    "--app=\"{0}\" --user-data-dir=\"{1}\" --window-size=1380,880 --no-first-run --no-default-browser-check",
                    url,
                    profileDir
                );
                uiPsi.UseShellExecute = false;

                Process uiProc = Process.Start(uiPsi);
                if (uiProc != null)
                {
                    uiProc.WaitForExit();
                }
            }
            else
            {
                Process.Start(url);
                return;
            }

            // Cleanly stop our dedicated backend server when the user closes the desktop app window
            if (backendProc != null && !backendProc.HasExited)
            {
                try { backendProc.Kill(); } catch { }
            }
        }
    }
}
