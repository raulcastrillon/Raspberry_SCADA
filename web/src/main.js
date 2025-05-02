document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("form");
  const loadingMessage = document.getElementById("loading");
  loadingMessage.style.display = "none";

  form.addEventListener("submit", async (event) => {
    event.preventDefault(); // Evita el comportamiento por defecto
    loadingMessage.style.display = "block"; // Muestra el mensaje de loading
    try {
      const mod = await import("@pages/Layout.jsx");
      cached = mod.default || mod;
      alert("Form submitted successfully!");
    } catch (error) {
      alert("An error occurred during login.");
    } finally {
      loadingMessage.style.display = "none"; // Oculta el mensaje de loading
    }
  });
});
