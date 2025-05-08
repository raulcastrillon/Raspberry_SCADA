import "./styles.css";

export default function Modal({ children }) {
  return (
    <div class="modal-overlay">
      <div class="modal-content">{children}</div>
    </div>
  );
}
