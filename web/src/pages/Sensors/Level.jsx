import TextField from "@components/TextField";
import useParams from "./useParams";

export default function Level({ value: valueInput, onChange }) {
  const [value, setValue] = useParams([0, 10], valueInput, onChange);

  return (
    <>
      <TextField
        type="text"
        label="Height"
        value={value[0]}
        onChange={(e) => setValue(0, e.target.value)}
      />
      <TextField
        type="text"
        label="Area"
        value={value[1]}
        onChange={(e) => setValue(1, e.target.value)}
      />
    </>
  );
}
