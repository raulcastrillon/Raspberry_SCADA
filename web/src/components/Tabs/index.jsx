import { useState } from "preact/hooks";
import "./style.css";

export default function Tabs({ tabs = [], onClick, children }) {
  const[activeTab, setActiveTab] = useState(tabs[0]);

  const handleClick = (event) => {
    const clickedTab = event.target.id.split("-")[1];
    setActiveTab(clickedTab);
    onClick(clickedTab);
  };

  return (
    <div class="tabs">
      <div class="tab-header">
        {tabs.map((tab, index) => (
          <button
            class={`tab-button ${tab === activeTab ? "active" : ""}`}
            id={`btn-${tab}`}
            key={index}
            onClick={handleClick}
          >
            {tab}
          </button>
        ))}
      </div>
      <div id="content-container" class="tab-content">
        {children}
      </div>
    </div>
  );
}
