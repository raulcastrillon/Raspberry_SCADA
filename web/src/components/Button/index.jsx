import "./style.css";

export default function Button({
  label,
  onClick,
  variant = "primary",
  ...props
}) {
  return (
    <button class={`boton ${variant}`} {...props} onClick={onClick}>
      {label}
    </button>
  );
}
