import typing
import unittest

from parameterized import parameterized

from utils.channel_access import ChannelAccess
from utils.emulator_launcher import EmulatorLauncher
from utils.ioc_launcher import BaseLauncher, get_default_ioc_dir
from utils.test_modes import TestModes
from utils.testing import get_running_lewis_and_ioc, parameterized_list, skip_if_pva, skip_if_recsim

DEVICE_PREFIX = "CHTOBISR_01"
EMULATOR = "chtobisr"


IOCS = [
    {
        "name": DEVICE_PREFIX,
        "directory": get_default_ioc_dir("CHTOBISR"),
        "emulator": EMULATOR,
        "macros": {
            "ADDR1": 1,
            "ADDR2": 2,
            "ADDR3": 3,
        },
        "pv_for_existence": "1:DISABLE",
    },
]

# IOC has no SIM records
TEST_MODES = [TestModes.DEVSIM]


class ChtobisrTests(unittest.TestCase):
    """
    Tests for the Coherent OBIS Laser Remote IOC.
    """

    def setUp(self):
        self._lewis, self._ioc = typing.cast(
            tuple[EmulatorLauncher, BaseLauncher],
            get_running_lewis_and_ioc(EMULATOR, DEVICE_PREFIX),
        )
        self.ca = {
            1: ChannelAccess(
                device_prefix=DEVICE_PREFIX + ":1", default_timeout=30, default_wait_time=0.0
            ),
            2: ChannelAccess(
                device_prefix=DEVICE_PREFIX + ":2", default_timeout=30, default_wait_time=0.0
            ),
            3: ChannelAccess(
                device_prefix=DEVICE_PREFIX + ":3", default_timeout=30, default_wait_time=0.0
            ),
        }
        self._lewis.backdoor_set_on_device("connected", True)
        self._lewis.backdoor_run_function_on_device("reset")

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    @skip_if_pva("Fails under PV access")
    def test_GIVEN_ID_requested_WHEN_device_connected_THEN_ID_is_returned(self, addr: int):
        expected_value = "Coherent OBIS Laser Remote - EMULATOR"
        self._lewis.backdoor_run_function_on_device("backdoor_set_id", [addr, expected_value])
        self.ca[addr].assert_that_pv_is("ID", expected_value)

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_ID_requested_WHEN_device_disconnected_THEN_alarm_is_raised(self, addr: int):
        self.ca[addr].assert_that_pv_alarm_is("ID", self.ca[addr].Alarms.NONE)
        with self._lewis.backdoor_simulate_disconnected_device():
            self.ca[addr].assert_that_pv_alarm_is("ID", self.ca[addr].Alarms.INVALID)
        # Assert alarms clear on reconnection
        self.ca[addr].assert_that_pv_alarm_is("ID", self.ca[addr].Alarms.NONE)

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_reset_requested_THEN_emulator_is_reset(self, addr: int):
        self._lewis.backdoor_run_function_on_device("backdoor_set_interlock", [addr, "ON"])
        self.ca[addr].assert_that_pv_is("INTERLOCK", "CLOSED")
        self._lewis.backdoor_run_function_on_device("reset")
        self.ca[addr].assert_that_pv_is("INTERLOCK", "OPEN")

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_reset_requested_WHEN_device_connected_THEN_device_is_reset(self, addr: int):
        self._lewis.backdoor_run_function_on_device("backdoor_set_interlock", [addr, "ON"])
        self.ca[addr].assert_that_pv_is("INTERLOCK", "CLOSED")
        self.ca[addr].set_pv_value("RESET:SP", "TRUE")
        self.ca[addr].assert_that_pv_is("INTERLOCK", "OPEN")

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_interlock_status_requested_WHEN_device_connected_THEN_interlock_status_is_returned(
        self, addr: int
    ):
        self._lewis.backdoor_run_function_on_device("backdoor_set_interlock", [addr, "OFF"])
        self.ca[addr].assert_that_pv_is("INTERLOCK", "OPEN")

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_status_requested_WHEN_lowest_status_bit_set_THEN_correct_status_code_is_returned(
        self,
        addr: int,
    ):
        expected_value = 0x0001
        self._lewis.backdoor_run_function_on_device(
            "backdoor_set_status", [addr, "laser_fault", True]
        )
        self.ca[addr].assert_that_pv_is("STAT:LOW.VAL", expected_value)

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_status_requested_WHEN_highest_status_bit_set_THEN_correct_status_code_is_returned(
        self,
        addr: int,
    ):
        expected_value = 0x8000
        self._lewis.backdoor_run_function_on_device(
            "backdoor_set_status", [addr, "controller_indicator", True]
        )
        self.ca[addr].assert_that_pv_is("STAT:HIGH.VAL", expected_value)

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_faults_requested_WHEN_lowest_fault_bit_set_THEN_correct_fault_code_is_returned(
        self, addr: int
    ):
        expected_value = 0x0001
        self._lewis.backdoor_run_function_on_device(
            "backdoor_set_fault", [addr, "base_plate_temp_fault", True]
        )
        self.ca[addr].assert_that_pv_is("FAULT:LOW.VAL", expected_value)

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_faults_requested_WHEN_highest_fault_bit_set_THEN_correct_fault_code_is_returned(
        self, addr: int
    ):
        expected_value = 0x8000
        self._lewis.backdoor_run_function_on_device(
            "backdoor_set_fault", [addr, "controller_status", True]
        )
        self.ca[addr].assert_that_pv_is("FAULT:HIGH.VAL", expected_value)

    @parameterized.expand(
        parameterized_list(
            [
                ("laser_fault", "STAT:LASER:FAULT"),
                ("laser_emission", "STAT:LASER:EMISSION"),
                ("laser_ready", "STAT:LASER:READY"),
                ("laser_standby", "STAT:LASER:STANDBY"),
                ("cdrh_delay", "STAT:LASER:CDRHDELAY"),
                ("laser_hardware_fault", "STAT:LASER:HWFAULT"),
                ("laser_error", "STAT:LASER:ERROR"),
                ("laser_power_calibration", "STAT:LASER:POWERCALIB"),
                ("laser_warm_up", "STAT:LASER:WARMUP"),
                ("laser_noise", "STAT:LASER:NOISE"),
                ("external_operating_mode", "STAT:LASER:EXTERNALOPERATING"),
                ("field_calibration", "STAT:LASER:FIELDCALIB"),
                ("laser_power_voltage", "STAT:LASER:POWERVOLTAGE"),
                ("controller_standby", "STAT:CONTROLLER:STANDBY"),
                ("controller_interlock", "STAT:CONTROLLER:INTERLOCK"),
                ("controller_enumeration", "STAT:CONTROLLER:ENUMERATION"),
                ("controller_error", "STAT:CONTROLLER:ERROR"),
                ("controller_fault", "STAT:CONTROLLER:FAULT"),
                ("remote_active", "STAT:CONTROLLER:REMOTEACTIVE"),
                ("controller_indicator", "STAT:CONTROLLER:INDICATOR"),
            ]
        )
    )
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_status_active_WHEN_read_status_THEN_pv_reads_status_state(
        self, _, backdoor_name, pv_name
    ):
        for state in [False, True]:
            self._lewis.backdoor_run_function_on_device(
                "backdoor_set_status", [1, backdoor_name, state]
            )
            self.ca[1].assert_that_pv_is(pv_name, str(state))

    @parameterized.expand(
        parameterized_list(
            [
                ("base_plate_temp_fault", "FAULT:LASER:BASEPLATETEMP"),
                ("diode_temp_fault", "FAULT:LASER:DIODETEMP"),
                ("internal_temp_fault", "FAULT:LASER:INTERNALTEMP"),
                ("laser_power_supply_fault", "FAULT:LASER:PSU"),
                ("i2c_error", "FAULT:LASER:I2CBUS"),
                ("over_current", "FAULT:LASER:OVERCURRENT"),
                ("laser_checksum_error", "FAULT:LASER:CHECKSUM"),
                ("checksum_recovery", "FAULT:LASER:CHECKSUMRECOVERY"),
                ("buffer_overflow", "FAULT:LASER:BUFFEROVERFLOW"),
                ("warm_up_limit_fault", "FAULT:LASER:WARMUPLIMIT"),
                ("tec_driver_error", "FAULT:LASER:TECDRIVER"),
                ("ccb_error", "FAULT:LASER:CCBERROR"),
                ("diode_temp_limit_error", "FAULT:LASER:DIODETEMPLIMIT"),
                ("laser_ready_fault", "FAULT:LASER:READY"),
                ("photodiode_fault", "FAULT:LASER:PHOTODIODE"),
                ("fatal_fault", "FAULT:LASER:FATAL"),
                ("startup_fault", "FAULT:LASER:STARTUP"),
                ("watchdog_timer_reset", "FAULT:LASER:WATCHDOG"),
                ("field_calibration", "FAULT:LASER:FIELDCALIB"),
                ("over_power", "FAULT:LASER:OVERPOWER"),
                ("controller_checksum", "FAULT:CONTROLLER:CHECKSUM"),
                ("controller_status", "FAULT:CONTROLLER:STATUS"),
            ]
        )
    )
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_fault_active_WHEN_read_faults_THEN_pv_reads_fault_state(
        self, _, backdoor_name, pv_name
    ):
        for state in [False, True]:
            self._lewis.backdoor_run_function_on_device(
                "backdoor_set_fault", [1, backdoor_name, state]
            )
            self.ca[1].assert_that_pv_is(pv_name, str(state))

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_source_power_set_then_power_read_back(self, addr: int):
        self.ca[addr].assert_setting_setpoint_sets_readback(1.23, "AMP")
        self.ca[addr].assert_setting_setpoint_sets_readback(4.56, "AMP")

    @parameterized.expand([(1,), (2,), (3,)])
    @skip_if_recsim("Lewis backdoor not available in RecSim")
    def test_GIVEN_source_state_set_then_state_read_back(self, addr: int):
        self.ca[addr].assert_setting_setpoint_sets_readback("ON", "STAT")
        self.ca[addr].assert_setting_setpoint_sets_readback("OFF", "STAT")
