from typing import Any
from Utils import T
import settings

class WPSettings(settings.Group):
    settings_key = "wii_party_settings"

    class AutoOpenWP(settings.Bool):
        """Enabling this will automatically open Wii Party when opening the client."""

    class WiiPartyJSONPath(settings.UserFilePath):
        """A path to your Wii Party Riivolution JSON file [Only needed for auto open]"""
        is_exe = False

        def browse(self: T, filetypes=None, **kwargs: Any) -> T | None:
            if filetypes is None:
                filetypes = [("JSON File", ".json")]

            return super().browse(filetypes, **kwargs)

    class DolphinPath(settings.UserFilePath):
        """A path to your installation of Dolphin Emulator [Only needed for auto open]"""
        is_exe = True

        def browse(self, filetypes=None, **kwargs):
            return super().browse(filetypes, **kwargs)

    auto_open: AutoOpenWP | bool = False
    wp_json_path: WiiPartyJSONPath | str = WiiPartyJSONPath("wii_party.iso")
    dolphin_path: DolphinPath | str = DolphinPath("dolphin.exe")