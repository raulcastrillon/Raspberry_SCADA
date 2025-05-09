import TextField from "@components/TextField";
import useParams from "./useParams";

export default function Bluetooth({ value: valueInput, onChange }) {
  const [value, setValue] = useParams([], valueInput, onChange);

  return (
    <TextField
      type="text"
      label="Address"
      value={value[0]}
      onChange={(e) => setValue(0, e.target.value)}
    />
  );
}
