"""Modbus TCP simulator for a solar inverter and battery storage unit."""

import asyncio
import math
from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusServerContext,
    ModbusSlaveContext,
)
from pymodbus.server import StartAsyncTcpServer

HOST = "0.0.0.0"
PORT = 502
POLL_INTERVAL_SECONDS = 1.0


def build_context() -> ModbusServerContext:
    """Initialize Modbus coils and holding registers for the inverter.

    Register map:
        Coil 0: Grid_Export_Enabled (1 = enabled, 0 = curtailed)
        HR 0: Solar_Power_W
        HR 1: Battery_SoC_Pct
        HR 2: DC_Bus_Voltage_x10
        HR 3: Inverter_Temp_x10
    """
    co_block = ModbusSequentialDataBlock(0, [1] * 10)
    hr_block = ModbusSequentialDataBlock(0, [2400, 78, 3920, 380] + [0] * 10)
    store = ModbusSlaveContext(co=co_block, hr=hr_block)
    return ModbusServerContext(slaves=store, single=True)


async def update_solar_telemetry(context: ModbusServerContext) -> None:
    """Continuously update simulated solar inverter registers."""
    step = 0
    battery_soc = 78

    while True:
        solar_factor = max(0.15, abs(math.sin(step * 0.05)))
        solar_power_w = int(3200 * solar_factor)
        dc_voltage_x10 = int(3850 + (solar_factor * 150))
        inverter_temp_x10 = int(340 + (solar_factor * 120))

        if step % 15 == 0 and battery_soc < 98:
            battery_soc += 1

        slave = context[0]
        export_enabled = slave.getValues(1, 0, count=1)[0]
        if not export_enabled:
            solar_power_w = 0

        slave.setValues(
            3, 0, [solar_power_w, battery_soc, dc_voltage_x10, inverter_temp_x10]
        )
        step += 1
        await asyncio.sleep(POLL_INTERVAL_SECONDS)


async def main() -> None:
    """Start the telemetry loop and Modbus TCP server."""
    context = build_context()
    telemetry_task = asyncio.create_task(update_solar_telemetry(context))
    try:
        print(f"[SOLAR-INV] Modbus TCP simulator listening on {HOST}:{PORT}", flush=True)
        await StartAsyncTcpServer(context=context, address=(HOST, PORT))
    finally:
        telemetry_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
