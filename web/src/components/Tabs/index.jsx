import React from "@ui/microreact.js";
import "./style.css";

export default function Tabs(props) {
  return (
    <div class="tabs">
      <div class="tab-header">
        {props.tabs.map((tab, index) => (
          <button
            class={`tab-button ${index === 0 ? "active" : ""}`}
            id={`btn-${tab.toLowerCase()}`}
            key={index}
            onClick={props.onClick}
          >
            {tab}
          </button>
        ))}
      </div>
      <div id="content-container" class="tab-content">
        {props.children}
      </div>
    </div>
  );
}
