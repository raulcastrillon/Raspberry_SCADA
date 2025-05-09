import "./styles.css";

export default function Divider({ maxWidth = 30, ...props }) {
  return <div class="divider" {...props} style={{ maxWidth: maxWidth }} />;
}
