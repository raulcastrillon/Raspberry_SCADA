import TextField from "@components/TextField";
import CheckboxField from "@components/CheckboxField";
import Label from "@components/Label";
import useParams from "./useParams";

export default function Modbus({ value: valueInput, onChange }) {
  const [value, setValue] = useParams(
    [1, 0, 2, 4, "int", 0],
    valueInput,
    onChange
  );

  return (
    <>
      <Label>Register</Label>
      <TextField
        type="text"
        label="Slave addr"
        value={value[0]}
        onChange={(e) => setValue(0, parseInt(e.target.value))}
      />
      <TextField
        type="text"
        label="Starting addr"
        value={value[1]}
        onChange={(e) => setValue(1, parseInt(e.target.value))}
      />
      <TextField
        type="text"
        label="Register qty"
        value={value[2]}
        onChange={(e) => setValue(2, parseInt(e.target.value))}
      />
      <TextField
        type="text"
        label="Function"
        select
        value={value[3]}
        onChange={(e) => setValue(3, parseInt(e.target.value))}
      >
        <option value="1">Read coils (0x01)</option>
        <option value="2">Read discrete inputs (0x02)</option>
        <option value="3">Read holding registers (0x03)</option>
        <option value="4">Read input registers (0x04)</option>
      </TextField>
      <TextField
        type="text"
        label="Type data"
        select
        value={value[4]}
        onChange={(e) => setValue(4, e.target.value)}
      >
        <option value="int">int</option>
        <option value="float">float</option>
        <option value="long">long</option>
        <option value="double">double</option>
      </TextField>
      <CheckboxField
        label="Signed"
        checked={parseInt(value[5]) === 1}
        onChange={(e) => setValue(5, e.target.checked ? 1 : 0)}
      />
    </>
  );
}
