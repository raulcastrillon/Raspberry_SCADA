import "./styles.css";

export default function Dividir({ maxWidth = 30, ...props }) {
  return <div class="divider" {...props} style={{ maxWidth: maxWidth }} />;
}
