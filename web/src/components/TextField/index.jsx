import React from "react";
import "./style.css";

export default function TextField({
  label,
  name = null,
  type = "text",
  placeholder = "",
  required = false,
  value,
  onChange,
}) {
  return (
    <div class="form-group">
      <fieldset>
        <legend>{label}</legend>
        <input
          type={type}
          name={name}
          placeholder={placeholder}
          required={required}
          value={value}
          onChange={onChange}
        />
      </fieldset>
    </div>
  );
}
