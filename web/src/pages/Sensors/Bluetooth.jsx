import TextField from "@components/TextField";
import useParams from "./useParams";

export default function Bluetooth({ index, records, setRecords }) {
  const [value, setValue] = useParams([], index, records, setRecords);

  return (
    <TextField
      type="text"
      label="Address"
      value={value(0)}
      onChange={(e) => setValue(0, e.target.value)}
    />
  );
}
