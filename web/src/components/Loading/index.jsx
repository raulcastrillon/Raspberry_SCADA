import "./styles.css"

export default function Loading() {
  return (
    <div class="modal-overlay">
      <div class="modal-content">
        <div class="spinner"></div>
        <p>Cargando...</p>
      </div>
    </div>
  );
}
