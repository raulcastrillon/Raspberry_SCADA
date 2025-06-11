import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import CheckboxField from "@components/CheckboxField";
import Label from "@components/Label";
import { useState } from "react";

export default function Device({
  formData,
  setFormData,
  onSaveForm,
  isLoading,
}) {
  const [reboot, setReboot] = useState(false);

  const handleChange = (event) => {
    let { name, value, checked, type } = event.target;
    if (type === "checkbox") {
      value = checked;
    }

    if (
      type === "number" ||
      name === "display_num_vars" ||
      name === "modbus_baudrate"
    ) {
      value = parseFloat(value);
    }

    if (name === "model" && formData.model !== value) {
      setReboot(true);
    }
    setFormData({ ...formData, [name]: value });
  };

  const onRestart = async () => {
    try {
      isLoading(true);
      await onSaveForm(formData);
      isLoading(false);
      await fetch("/api/restart");
    } catch (e) {
      console.log("Reset");
    }
  };

  return (
    <Stack>
      {reboot && (
        <>
          <Label style={{ color: "red" }}>
            This change requires a restart.
          </Label>
          <Button
            onClick={onRestart}
            label="Save/Restart"
            variant="secondary"
          />
        </>
      )}
      <TextField
        label="Model Sense"
        name="model"
        select
        value={formData.model}
        onChange={handleChange}
      >
        <option value="shield_1">I/O Analog</option>
        <option value="shield_2">Temperature</option>
        <option value="shield_3">Modbus</option>
      </TextField>
      {formData.model == "shield_1" && (
        <>
          <Label>Analog Config</Label>
          <CheckboxField
            label="Level"
            checked={formData.is_level}
            name="is_level"
            onChange={handleChange}
          />
          {formData.is_level && (
            <>
              <TextField
                type="text"
                label="Height"
                name="level_height"
                value={formData.level_height}
                onChange={handleChange}
              />
              <TextField
                type="text"
                label="Area"
                name="level_area"
                value={formData.level_area}
                onChange={handleChange}
              />
            </>
          )}
        </>
      )}
      {formData.model == "shield_3" && (
        <>
          <Label>Modbus Config</Label>
          <TextField
            label="Baudrate"
            name="modbus_baudrate"
            select
            value={formData.modbus_baudrate}
            onChange={handleChange}
          >
            <option value="9600">9600</option>
            <option value="19200">19200</option>
            <option value="38400">38400</option>
            <option value="57600">57600</option>
            <option value="115200">115200</option>
          </TextField>
          <CheckboxField
            label="Modbus Slave"
            checked={formData.modbus_slave}
            name="modbus_slave"
            onChange={handleChange}
          />
          {formData.modbus_slave ? (
            <TextField
              label="Modbus ID"
              type="number"
              name="modbus_id"
              value={formData.modbus_id}
              onChange={handleChange}
            />
          ) : (
            <CheckboxField
              label="Preload Energy+"
              checked={formData.modbus_energy}
              name="modbus_energy"
              onChange={handleChange}
            />
          )}
        </>
      )}
      <Label>General</Label>
      <TextField
        label="Time zone"
        select
        name="time_zone"
        value={formData.time_zone}
        onChange={handleChange}
      >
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
        label="Reporting period (Sec)"
        min="1"
        max="1000"
        step="1"
        type="number"
        name="reporting_period"
        value={formData.reporting_period}
        onChange={handleChange}
      />
      <TextField
        type="number"
        label="Display"
        select
        name="display_num_vars"
        value={formData.display_num_vars}
        onChange={handleChange}
      >
        <option value="4">4 Variables</option>
        <option value="6">6 Variables</option>
        <option value="13">13 Variables</option>
        <option value="20">20 Variables</option>
      </TextField>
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
      <Button onClick={() => onSaveForm(formData)} label="Aceptar" />
    </Stack>
  );
}
