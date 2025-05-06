import "./style.css";

export default function TextField({
  label,
  name = null,
  type = "text",
  placeholder = "",
  required = false,
  select = false,
  value,
  onChange,
  children,
  ...props
}) {
  return (
    <div class="form-group">
      <fieldset class="form-fieldset">
        <legend class="form-legend">{label}</legend>
        {select ? (
          <select
            {...props}
            class="form-select"
            name={name}
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            required={required}
          >
            {children}
          </select>
        ) : (
          <input
            {...props}
            class="form-input"
            type={type}
            name={name}
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            required={required}
          />
        )}
      </fieldset>
    </div>
  );
}
