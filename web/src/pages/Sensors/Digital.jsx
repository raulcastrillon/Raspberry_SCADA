import CheckboxField from "@components/CheckboxField";
import useParams from "./useParams";
import TextField from "@components/TextField";

const DI_TYPES = [
  { value: 0, label: "Digital Input" },
  { value: 1, label: "Pulses Counter" },
  { value: 2, label: "Time Counter" },
];

export default function Digital({ value: valueInput, onChange }) {
  const [value, setValue] = useParams([0, 0, 0, 1000], valueInput, onChange);
  return (
    <>
      <TextField
        label="Type"
        type="di-type"
        select
        value={value[0] || 0}
        autocomplete="off"
        onChange={(e) => {
          const newValue = parseInt(e.target.value);
          const validValues = DI_TYPES.map(type => type.value);
          if (validValues.includes(newValue)) {
            setValue(0, newValue);
          }
        }}
      >
        {DI_TYPES.map((type) => (
          <option value={type.value} key={type.value}>
            {type.label}
          </option>
        ))}
      </TextField>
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
