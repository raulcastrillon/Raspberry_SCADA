import React from "react";
import "./styles.css";

export default function Paper({ children, className = "", ...props }) {
  return (
    <div class={`bg-paper ${className}`} {...props}>
      {children}
    </div>
  );
}
