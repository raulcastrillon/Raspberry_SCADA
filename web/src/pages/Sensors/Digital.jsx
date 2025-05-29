import CheckboxField from "@components/CheckboxField";
import useParams from "./useParams";

export default function Digital({ value: valueInput, onChange }) {
  const [value, setValue] = useParams([0, 0, 0], valueInput, onChange);

  console.log("Digital", valueInput, value);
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
        onChange={(e) => setValue(1, e.target.checked ? 1 : 0)}
      />
    </>
  );
}
