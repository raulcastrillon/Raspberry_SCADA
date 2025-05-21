import "./styles.css";

export default function Label({ children, ...props }) {
  return (
    <label class="label" {...props}>
      {children}
    </label>
  );
}
