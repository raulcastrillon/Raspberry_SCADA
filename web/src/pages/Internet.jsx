import { useState, useEffect } from "preact/hooks";
import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import CheckboxField from "@components/CheckboxField";
import Label from "@components/Label";

export default function Internet({ formData, setFormData, onSaveForm }) {
  const [ssid, setSsid] = useState([]);

  useEffect(() => {
    fetch("/api/scan")
      .then((response) => response.json())
      .then((data) => {
        if (Array.isArray(data)) {
          setSsid(data);
        }
      })
      .catch((error) => console.error("Error fetching SSID:", error));
  }, []);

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
      <Label>WIFI</Label>
      <CheckboxField
        label="Hidden Ssid"
        name="hidden_ssid"
        checked={formData.hidden_ssid}
        onChange={handleChange}
      />
      {formData.hidden_ssid ? (
        <TextField
          label="SSID"
          name="ssid"
          value={formData.ssid}
          onChange={handleChange}
          autocomplete="off"
        />
      ) : (
        <TextField
          label="SSID"
          name="ssid"
          select
          value={formData.ssid}
          onChange={handleChange}
          autocomplete="off"
        >
          {ssid.map((item) => (
            <option key={item.ssid} value={item.ssid}>
              {item.ssid}
            </option>
          ))}
        </TextField>
      )}
      <TextField
        label="Password"
        type={formData.view_password ? "text" : "password"}
        name="password"
        value={formData.password}
        onChange={handleChange}
        autocomplete="off"
      />

      <CheckboxField
        label="View Password"
        name="view_password"
        checked={formData.view_password}
        onChange={handleChange}
      />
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
          <TextField
            label="Dns"
            name="dns"
            value={formData.dns}
            onChange={handleChange}
            autocomplete="off"
          />
        </>
      )}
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
      <Button onClick={() => onSaveForm(formData)} label="Aceptar" />
    </Stack>
  );
}
