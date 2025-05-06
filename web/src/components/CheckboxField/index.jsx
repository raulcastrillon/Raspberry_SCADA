import "./styles.css";

export default function CheckboxField({
  label,
  name = null,
  placeholder = "",
  required = false,
  select = false,
  checked = false,
  onChange,
  children,
  ...props
}) {
  return (
    <div class="checkbox-group">
      <input
        {...props}
        name={name}
        checked={checked}
        value={checked}
        onChange={onChange}
        required={required}
        id={`checkbox-group-id-${name}`}
        type="checkbox"
        placeholder=""
      />
      <label for={`checkbox-group-id-${name}`}>{label}</label>
    </div>
  );
}
