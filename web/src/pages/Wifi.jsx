import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import CheckboxField from "@components/CheckboxField";
import Dividir from "@components/Dividir";
import Label from "@components/Label";

export default function Wifi({ formData, setFormData, onSaveForm }) {
  const handleChange = (event) => {
    let { name, value, checked, type } = event.target;
    if (type === "checkbox") {
      value = checked;
    }
    setFormData({ ...formData, [name]: value });
  };

  return (
    <Stack>
      <TextField
        label="SSID"
        name="ssid"
        value={formData.ssid}
        onChange={handleChange}
        autocomplete="off"
      />
      <TextField
        label="Password"
        type={formData.checkbox ? "text" : "password"}
        name="password"
        value={formData.password}
        onChange={handleChange}
        autocomplete="off"
      />
      <CheckboxField
        label="View Password"
        name="checkbox"
        checked={formData.checkbox}
        onChange={handleChange}
      />
      <Dividir />
      <CheckboxField
        label="DHCP"
        name="dhcp"
        checked={formData.dhcp}
        onChange={handleChange}
      />
      {!formData.dhcp && (
        <>
          <TextField
            label="Ip"
            name="local_ip"
            value={formData.local_ip}
            onChange={handleChange}
            autocomplete="off"
          />
          <TextField
            label="Mask"
            name="mask"
            value={formData.mask}
            onChange={handleChange}
            autocomplete="off"
          />
          <TextField
            label="Gateway"
            name="gateway"
            value={formData.gateway}
            onChange={handleChange}
            autocomplete="off"
          />
        </>
      )}
      <Dividir />
      <Label>LTE</Label>
      <TextField
        label="Apn"
        name="apn"
        value={formData.apn}
        onChange={handleChange}
        autocomplete="off"
      />
      <TextField
        label="User"
        name="apn_user"
        value={formData.apn_user}
        onChange={handleChange}
        autocomplete="off"
      />
      <TextField
        label="Password"
        name="apn_password"
        value={formData.apn_password}
        onChange={handleChange}
        autocomplete="off"
      />

      <Button onClick={onSaveForm} label="Aceptar" />
    </Stack>
  );
}
