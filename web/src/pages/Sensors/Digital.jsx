import CheckboxField from "@components/CheckboxField";
import useParams from "./useParams";

export default function Digital({ index, records, setRecords }) {
  const [value, setValue] = useParams([0], index, records, setRecords);

  return (
    <CheckboxField
      label="Signed"
      checked={value(5) === "1"}
      onChange={(e) => setValue(5, e.target.checked ? "1" : "0")}
    />
  );
}
