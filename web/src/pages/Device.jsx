import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import CheckboxField from "@components/CheckboxField";

export default function Device({ formData, setFormData, onSaveForm }) {
  const handleChange = (event) => {
    let { name, value, checked, type } = event.target;
    if (type === "checkbox") {
      value = checked;
    }
    if (type === "number") {
      value = parseFloat(value);
    }
    setFormData({ ...formData, [name]: value });
  };

  return (
    <Stack>
      <TextField
        label="Model"
        name="model"
        select
        value={formData.model}
        onChange={handleChange}
      >
        <option value="rh_temp">rh_temp</option>
        <option value="4_20ma">4_20ma)</option>
        <option value="pulse_pro">pulse_pro</option>
        <option value="level">level</option>
        <option value="modbus_master">modbus_master</option>
        <option value="modbus_slave">modbus_slave</option>
        <option value="tester">tester</option>
      </TextField>
      {formData.model == "modbus_master" && (
        <TextField
          label="Modbus Registers"
          name="modbus_registers"
          type="number"
          value={formData.modbus_registers}
          onChange={handleChange}
        />
      )}
      {formData.model == "modbus_slave" && (
        <TextField
          label="Slave Address"
          type="number"
          name="addr_modbus"
          value={formData.addr_modbus}
          onChange={handleChange}
        />
      )}
      <TextField
        label="Time zone"
        name="time_zone"
        select
        value={formData.time_zone}
        onChange={handleChange}
      >
        <option value="UTC">UTC (Coordinated Universal Time)</option>
        <option value="America/New_York">Eastern Time (US & Canada)</option>
        <option value="America/Chicago">Central Time (US & Canada)</option>
        <option value="America/Denver">Mountain Time (US & Canada)</option>
        <option value="America/Los_Angeles">Pacific Time (US & Canada)</option>
        <option value="Europe/London">London (UK)</option>
        <option value="Europe/Berlin">Berlin (Germany)</option>
        <option value="Asia/Tokyo">Tokyo (Japan)</option>
        <option value="Asia/Shanghai">Shanghai (China)</option>
        <option value="Asia/Kolkata">India Standard Time</option>
        <option value="America/Bogota">Bogotá (Colombia)</option>
        <option value="America/Sao_Paulo">São Paulo (Brazil)</option>
        <option value="Australia/Sydney">Sydney (Australia)</option>
      </TextField>
      <TextField
        label="Reporting period (min)"
        type="number"
        min="1"
        max="1000"
        step="1"
        name="reporting_period"
        value={formData.reporting_period}
        onChange={handleChange}
      />
      <TextField
        label="Device Name"
        name="device_name"
        value={formData.device_name}
        onChange={handleChange}
      />
      <TextField
        label="Api key"
        name="api_key"
        value={formData.api_key}
        onChange={handleChange}
      />
      <CheckboxField
        label="Bluetooth"
        checked={formData.bluetooth}
        name="bluetooth"
        onChange={handleChange}
      />
      {formData.bluetooth && (
        <TextField
          label="Bluetooth Serials"
          name="bluetooth_serials"
          value={formData.bluetooth_serials}
          onChange={handleChange}
        />
      )}
      <Button onClick={onSaveForm} label="Aceptar" />
    </Stack>
  );
}
