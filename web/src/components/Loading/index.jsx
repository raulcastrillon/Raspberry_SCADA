import Modal from "@components/Modal";
import "./styles.css";

export default function Loading() {
  return (
    <Modal>
      <div class="spinner"></div>
      <p>Cargando...</p>
    </Modal>
  );
}
