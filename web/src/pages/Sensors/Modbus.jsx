import TextField from "@components/TextField";
import CheckboxField from "@components/CheckboxField";
import Label from "@components/Label";
import useParams from "./useParams";

export default function Modbus({ value: valueInput, onChange }) {
  const [value, setValue] = useParams(
    [1, 4, 0, 2, "int", ">", 0],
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
        label="Function"
        select
        value={parseInt(value[1])}
        onChange={(e) => setValue(1, parseInt(e.target.value))}
      >
        <option value="1">Read coils (0x01)</option>
        <option value="2">Read discrete inputs (0x02)</option>
        <option value="3">Read holding registers (0x03)</option>
        <option value="4">Read input registers (0x04)</option>
      </TextField>
      <TextField
        type="text"
        label="Register addr"
        value={parseInt(value[2])}
        onChange={(e) => setValue(2, parseInt(e.target.value))}
      />
      {/* <TextField
        type="text"
        label="Register qty"
        value={parseInt(value[3])}
        onChange={(e) => setValue(3, parseInt(e.target.value))}
      /> */}
      <TextField
        type="text"
        label="Type data"
        select
        value={`${parseInt(value[3])},${value[4]}`}
        onChange={(e) => setValue([3, 4], e.target.value.split(","))}
      >
        <option value="1,short">Short (2 bytes)</option>
        <option value="2,int">Int (4 bytes)</option>
        <option value="2,long">Long (4 bytes)</option>
        <option value="4,longlong">Long Long (8 bytes)</option>
        <option value="2,float">Float (4 bytes)</option>
        <option value="4,double">Double (8 bytes)</option>
        {/* <option value="1,ascii">Ascii</option>
        <option value="1,datetime">Datetime</option> */}
      </TextField>
      <TextField
        type="text"
        label="Type data"
        select
        value={value[5]}
        onChange={(e) => setValue(5, e.target.value)}
      >
        <option value=">">Big-endian</option>
        <option value="<">Little-endian</option>
        <option value=">SWAP">Big-endian swap</option>
        <option value="<SWAP">Little-endian swap</option>
      </TextField>
      <CheckboxField
        label="Signed"
        checked={parseInt(value[6]) === 1}
        onChange={(e) => setValue(6, e.target.checked ? 1 : 0)}
      />
    </>
  );
}
