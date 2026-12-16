import asyncio
import math
from pymodbus.datastore import (
	ModbusSequentialDataBlock,
	ModbusServerContext,
	ModbusSlaveContext,

)
from pymodbus.server import StartAsyncTcpServer

def build_context() -> ModbusServerContext:
	# Coils: Coil 0 = Grid Export Enabled 
	co_block = ModbusSequentialDataBlock(0, [1] * 10)
	hr_block = ModbusSequentialDataBlock(0, [2400, 78, 3920, 380] + [0]*10)
	store = ModbusSlaveContext(co=co_block, hr=hr_block)
	return ModbusServerContext(slaves=store, single=True)
async def update_solar_telemetry(context: ModbusServerContext):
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

        slave.setValues(3, 0, [solar_power_w, battery_soc, dc_voltage_x10, inverter_temp_x10])
        step += 1
        await asyncio.sleep(1.0)
