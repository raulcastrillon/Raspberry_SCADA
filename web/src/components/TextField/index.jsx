export default function TextField({ label, type = "text", value, onChange }) {
  return (
    <div>
      <label>
        {label}
        <input type={type} name={label} value={value} onChange={onChange} />
      </label>
    </div>
  );
}
