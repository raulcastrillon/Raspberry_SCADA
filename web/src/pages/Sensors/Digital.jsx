import CheckboxField from "@components/CheckboxField";
import useParams from "./useParams";
import TextField from "@components/TextField";

export default function Digital({ value: valueInput, onChange }) {
  const [value, setValue] = useParams([0, 0, 0, 1000], valueInput, onChange);
  return (
    <>
      <CheckboxField
        label="Counting on High"
        checked={parseInt(value[0]) === 1}
        onChange={(e) => setValue(0, e.target.checked ? 1 : 0)}
      />
      <CheckboxField
        label="Inverted Logic"
        checked={parseInt(value[1]) === 1}
        onChange={(e) => setValue(1, e.target.checked ? 1 : 0)}
      />
      <CheckboxField
        label="Rpm Mode"
        checked={parseInt(value[2]) === 1}
        onChange={(e) => setValue(2, e.target.checked ? 1 : 0)}
      />
      <TextField
        type="number"
        label="Filtro (ns)"
        value={parseInt(value[3])}
        onChange={(e) => setValue(3, parseInt(e.target.value))}
      />
    </>
  );
}
