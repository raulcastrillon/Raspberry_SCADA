import "./styles.css";

export default function Modal({ children, actions }) {
  return (
    <div class="modal-overlay">
      <div class="modal-content">
        <div class="modal-scroll">{children}</div>
        {actions && <div class="modal-toolbar">{actions}</div>}
      </div>
    </div>
  );
}
