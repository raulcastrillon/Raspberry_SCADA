import React from "react";
import "./style.css";

export default function Button({ label, onClick }) {
  return <button class="boton" onClick={onClick}>{label}</button>;
}
