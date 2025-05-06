import "./style.css";

export default function Tabs({ tabs = [], onClick, children }) {
  return (
    <div class="tabs">
      <div class="tab-header">
        {tabs.map((tab, index) => (
          <button
            class={`tab-button ${index === 0 ? "active" : ""}`}
            id={`btn-${tab.toLowerCase()}`}
            key={index}
            onClick={onClick}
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
