import os
import unittest
from pathlib import Path
from unittest import mock

import app


ROOT = Path(__file__).resolve().parents[1]
WINDOWS_LAUNCHER = ROOT / "Sistema Financeiro - Distribuicao" / "Windows" / "Aplicativo" / "Abrir Sistema Financeiro.bat"
WINDOWS_HOSTS = ROOT / "Sistema Financeiro - Distribuicao" / "Windows" / "configurar_windows.ps1"
MACOS_HOSTS = ROOT / "Sistema Financeiro - Distribuicao" / "MacOS" / "configurar_mac.sh"
MACOS_INSTALLER = ROOT / "Sistema Financeiro - Distribuicao" / "MacOS" / "Instalar Sistema Financeiro.command"
MACOS_INFO_PLIST = ROOT / "Sistema Financeiro - Distribuicao" / "MacOS" / "Aplicativo" / "Sistema Financeiro.app" / "Contents" / "Info.plist"
MACOS_LAUNCHER_SOURCE = ROOT / "launcher.c"
MACOS_WORKFLOW = ROOT / ".github" / "workflows" / "build-macos.yml"


class NetworkDistributionTests(unittest.TestCase):
    def test_non_local_defaults_do_not_contain_installation_network(self):
        self.assertEqual(app.DEFAULT_ALLOWED_HOSTS, frozenset())
        self.assertEqual(app.DEFAULT_ALLOWED_ORIGINS, frozenset())

    def test_explicit_lan_configuration_accepts_runtime_ip(self):
        with (
            mock.patch.object(app, "PORT", 8010),
            mock.patch.object(app, "PUBLIC_URL", "http://192.168.50.25:8010"),
            mock.patch.dict(
                os.environ,
                {
                    "APP_ALLOWED_HOSTS": "192.168.50.25,192.168.50.25:8010",
                    "APP_ALLOWED_ORIGINS": "http://192.168.50.25:8010",
                },
                clear=False,
            ),
        ):
            handler = object.__new__(app.AppHandler)
            self.assertTrue(handler.is_allowed_host("192.168.50.25:8010"))
            self.assertTrue(handler.is_allowed_origin("http://192.168.50.25:8010"))

    def test_windows_launcher_propagates_detected_ip_after_detection(self):
        source = WINDOWS_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("EnableDelayedExpansion", source)
        self.assertIn("Get-NetIPConfiguration", source)
        self.assertIn("!LOCAL_IP!", source)
        self.assertNotIn("192.168.1.212", source)

    def test_hosts_scripts_receive_operator_network_values(self):
        windows_source = WINDOWS_HOSTS.read_text(encoding="utf-8")
        macos_source = MACOS_HOSTS.read_text(encoding="utf-8")
        self.assertIn("param(", windows_source)
        self.assertIn("$Ip", windows_source)
        self.assertIn("$Domain", windows_source)
        self.assertIn('IP="${1:-}"', macos_source)
        self.assertIn('DOMAIN="${2:-}"', macos_source)
        self.assertIn('PORT="${3:-8030}"', macos_source)
        self.assertNotIn("192.168.1.212", windows_source)
        self.assertNotIn("192.168.1.212", macos_source)

    def test_macos_launcher_uses_portable_pyinstaller_runtime(self):
        source = MACOS_LAUNCHER_SOURCE.read_text(encoding="utf-8")
        self.assertIn("HOME", source)
        self.assertIn("Documents/Sistema Financeiro", source)
        self.assertIn("SistemaFinanceiro/SistemaFinanceiro", source)
        self.assertIn("SISTEMA_FINANCEIRO_DATA_DIR", source)
        self.assertNotIn("/Users/", source)

    def test_macos_workflow_compiles_universal_launcher(self):
        workflow = MACOS_WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("-arch arm64", workflow)
        self.assertIn("-arch x86_64", workflow)
        self.assertIn("lipo -info", workflow)
        self.assertIn("Contents/MacOS/launcher", workflow)

    def test_macos_bundle_template_preserves_launcher_metadata(self):
        source = MACOS_INFO_PLIST.read_text(encoding="utf-8")
        self.assertIn("<key>CFBundleExecutable</key>", source)
        self.assertIn("<string>launcher</string>", source)
        self.assertIn("<key>CFBundlePackageType</key>", source)
        self.assertIn("<string>APPL</string>", source)

    def test_macos_installer_passes_source_as_quoted_applescript_argument(self):
        source = MACOS_INSTALLER.read_text(encoding="utf-8")
        self.assertIn('/usr/bin/osascript - "$APP_SOURCE" <<\'APPLESCRIPT\'', source)
        self.assertIn("set sourcePath to item 1 of argv", source)
        self.assertIn("quoted form of sourcePath", source)
        self.assertNotIn("'$APP_SOURCE'", source)
        self.assertNotIn('do shell script \\"', source)


if __name__ == "__main__":
    unittest.main()
