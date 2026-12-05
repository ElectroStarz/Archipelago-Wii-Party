from logging import Logger
from typing import Any
import Utils
import dolphin_memory_engine as dme
import asyncio
import psutil
from .memory_addresses import AddrInfo, AddrType

WP_GAME_VERSION: str | None = None

# Process names used by the common Dolphin builds and forks. Store names
# without the optional Windows .exe suffix so one list works on every OS.
STANDARD_DOLPHIN_PROCESS_NAMES = frozenset({
    "dolphin",
    "dolphinqt2",
    "dolphin-emu",
    "dolphin-emu-qt2",
    "dolphin-emu-wx",
})

FORK_DOLPHIN_PROCESS_NAMES = frozenset({
    "slippi dolphin",
    "slippi-dolphin",
    "slippi_dolphin",
    "dolphinmpn",
    "dolphin mpn",
    "dolphin-mpn",
    "primehack",
    "ishiiruka",
})

SUPPORTED_DOLPHIN_PROCESS_NAMES = STANDARD_DOLPHIN_PROCESS_NAMES | FORK_DOLPHIN_PROCESS_NAMES

class DolphinException(Exception):
    pass

class DolphinClient:
    def __init__(self, logger: Logger):
        self.dme = dme
        self.logger = logger
        self.attempt = 1
        self.told_region = False
        self.told_fork_warning = False
        self.resolved_addrs = {}


    @staticmethod
    def get_running_dolphin_processes() -> list[str]:
        """Return the names of running supported Dolphin processes."""
        running_processes = []

        # Iterate through all running processes across the OS
        for proc in psutil.process_iter(['name']):
            try:
                process_name = proc.info['name']
                if process_name is None:
                    continue

                # Windows adds .exe; normalise it and compare case-insensitively
                # so the same aliases work on Windows, macOS, and Linux.
                normalised_name = process_name.casefold().removesuffix(".exe")
                if normalised_name in SUPPORTED_DOLPHIN_PROCESS_NAMES:
                    running_processes.append(process_name)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        return running_processes

    @classmethod
    def check_for_dolphin(cls) -> int:
        dolphin_count = len(cls.get_running_dolphin_processes())

        if dolphin_count > 1:
            return 2
        elif dolphin_count == 1:
            return 1
        else:
            return 0

    async def attempt_to_hook(self):
        fork_processes = [
            process_name
            for process_name in self.get_running_dolphin_processes()
            if process_name.casefold().removesuffix(".exe") in FORK_DOLPHIN_PROCESS_NAMES
        ]
        if fork_processes and not self.told_fork_warning:
            self.logger.warning(
                "Detected Dolphin fork: %s. Wii Party AP is developed and tested with standard Dolphin, "
                "memory addresses or client behaviour may not work correctly. Please report back if things work or don't.",
                ", ".join(fork_processes),
            )
            self.told_fork_warning = True

        if not self.dme.is_hooked():
            self.logger.info(f"Attempting to hook: Attempt {self.attempt}")
            self.dme.hook()

        if self.dme.is_hooked():
            self.logger.info("Hooked successfully!")
            self.attempt = 1  # Reset counter on success
        else:
            dolphin_status = self.check_for_dolphin()

            if dolphin_status == 0:
                self.logger.info("Failed to hook! Dolphin isn't running!")
            elif dolphin_status == 1:
                self.logger.info("Failed to hook! Wii Party isn't running!")
            elif dolphin_status == 2:
                self.logger.info("Failed to hook! Too many Dolphin instances are running!")

            self.attempt += 1
            await asyncio.sleep(5)

    def check_region(self):
        global WP_GAME_VERSION

        try:
            byte = self.dme.read_bytes(0x80000000, 6)
            decoded = byte.decode("utf-8", errors="ignore")
        except RuntimeError:
            self.logger.info("Waiting for memory to initialise...")
            return False

        if decoded == "SUPP01":
            detected_version = "PAL"
        elif decoded == "SUPE01":
            detected_version = "NTSC-U"
        else:
            WP_GAME_VERSION = None
            self.told_region = False
            self.logger.info(f"Unsupported or unreadable game ID: {decoded!r}")
            return False

        if WP_GAME_VERSION != detected_version:
            self.told_region = False

        WP_GAME_VERSION = detected_version
        if not self.told_region:
            self.logger.info(f"{detected_version} Detected!")
            self.told_region = True

        return True

    def is_hooked(self):
        if self.dme.is_hooked():
            return True
        else:
            return False

    def _assert_hooked(self):
        if not self.dme.is_hooked():
            raise DolphinException("Not hooked to Dolphin")

    def disconnect(self):
        global WP_GAME_VERSION

        if self.dme.is_hooked():
            self.dme.un_hook()

        WP_GAME_VERSION = None
        self.told_region = False
        self.told_fork_warning = False

    def _resolve_addr(self, address: AddrInfo) -> int:
        """Resolves chained AddrInfos and pointers in an address"""

        self._assert_hooked()

        if address.addr in self.resolved_addrs:
            return self.resolved_addrs[address.addr]

        chain: list[AddrInfo] = []
        curr: AddrInfo | int = address

        while isinstance(curr, AddrInfo):
            chain.append(curr)
            curr = curr.addr

        if not isinstance(curr, int):
            raise TypeError(f"Expected int or AddrInfo for addr, got {type(curr).__name__}")

        addr = curr
        # Walk from innermost/base AddrInfo outward to outermost
        for node in reversed(chain):
            if node.pointers:
                addr = self.dme.follow_pointers(addr, list(node.pointers))

        self.resolved_addrs[address.addr] = addr
        return addr

    def read(self, address: AddrInfo) -> Any:
        self._assert_hooked()

        addr = self._resolve_addr(address)

        match address.type:
            case AddrType.BYTE:
                return self.dme.read_byte(addr)
            case AddrType.HALFWORD:
                return int.from_bytes(self.dme.read_bytes(addr, 2), "big")
            case AddrType.WORD:
                return self.dme.read_word(addr)
            case AddrType.FLOAT:
                return self.dme.read_float(addr)
            case AddrType.STRING:
                return self.dme.read_bytes(addr, 5).decode("utf-8", errors="ignore").rstrip('\x00')
            case _:
                raise ValueError(f"AddrInfo.type={address.type} doesn't exist inside the class!")

    def write(self, address: AddrInfo, value: Any):
        self._assert_hooked()

        addr = self._resolve_addr(address)

        match address.type:
            case AddrType.BYTE:
                self.dme.write_byte(addr, int(value))
            case AddrType.HALFWORD:
                self.dme.write_bytes(addr, int(value).to_bytes(2, "big"))
            case AddrType.WORD:
                self.dme.write_word(addr, int(value))
            case AddrType.FLOAT:
                self.dme.write_float(addr, float(value))
            case AddrType.STRING:
                self.dme.write_bytes(addr, value.encode("utf-8"))
            case _:
                raise ValueError(f"AddrInfo.type={address.type} doesn't exist inside the class!")