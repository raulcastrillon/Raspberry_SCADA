// Componente para la configuración WiFi
import { ID, baseStyles } from '../constants.js';
import { utils } from '../utils.js';

export class WifiComponent extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.data = { ssid: "", password: "" };
  }

  connectedCallback() {
    this.render();
    setTimeout(() => this.scanNetworks(), 1000);
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>${baseStyles}</style>
      <fieldset>
        <legend>Wifi</legend>
        <h3>SSID:</h3>
        <select id="${ID.SSID_SEL}">
          <option></option>
          <option value="customOption">[Hidden Network]</option>
        </select><input style="display: none;" id="${ID.SSID}" />
        <h3>Password:</h3>
        <div class="password-container">
          <input type="password" id="${ID.PASSWORD}" placeholder="Password" />
          <button type="button" class="btn-toggle-password" id="toggle-password">
            <span id="visibilityIconContainer">
              <svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="#e3e3e3"><path d="m644-428-58-58q9-47-27-88t-93-32l-58-58q17-8 34.5-12t37.5-4q75 0 127.5 52.5T660-500q0 20-4 37.5T644-428Zm128 126-58-56q38-29 67.5-63.5T832-500q-50-101-143.5-160.5T480-720q-29 0-57 4t-55 12l-62-62q41-17 84-25.5t90-8.5q151 0 269 83.5T920-500q-23 59-60.5 109.5T772-302Zm20 246L624-222q-35 11-70.5 16.5T480-200q-151 0-269-83.5T40-500q21-53 53-98.5t73-81.5L56-792l56-56 736 736-56 56ZM222-624q-29 26-53 57t-41 67q50 101 143.5 160.5T480-280q20 0 39-2.5t39-5.5l-36-38q-11 3-21 4.5t-21 1.5q-75 0-127.5-52.5T300-500q0-11 1.5-21t4.5-21l-84-82Zm319 93Zm-151 75Z"/></svg>
            </span>
          </button>
        </div>
      </fieldset>
    `;

    this.setupEventListeners();
  }

  setupEventListeners() {
    const combox = this.shadowRoot.getElementById(ID.SSID_SEL);
    const ssidInput = this.shadowRoot.getElementById(ID.SSID);
    const togglePasswordBtn = this.shadowRoot.getElementById('toggle-password');

    if (combox) {
      combox.addEventListener('change', (e) => this.onChangeSelect(e.target));
    }
    
    if (ssidInput) {
      ssidInput.addEventListener('change', (e) => this.onChangeInput(e.target));
    }
    
    if (togglePasswordBtn) {
      togglePasswordBtn.addEventListener('click', () => utils.togglePasswordVisibility(ID.PASSWORD, this.shadowRoot));
    }
  }

  onChangeSelect(select) {
    const ssidInput = this.shadowRoot.getElementById(ID.SSID);
    
    if (select.options[select.selectedIndex].value === "customOption") {
      utils.toggleField(select, ssidInput);
      select.selectedIndex = "0";
    }
    
    if (ssidInput) {
      ssidInput.value = select.value;
    }
  }

  onChangeInput(input) {
    if (input.value === "") {
      utils.toggleField(input, input.previousSibling);
    }
  }

  async scanNetworks() {
    try {
      const response = await fetch('/scan');
      if (response.status >= 200 && response.status < 400) {
        const data = await response.json();
        const combox = this.shadowRoot.getElementById(ID.SSID_SEL);
        
        if (combox) {
          let optionList = '<option></option><option value="customOption">[Hidden Network]</option>';
          for (let i = 0; i < data.length; i++) {
            optionList += `<option value="${data[i].ssid}">${data[i].ssid}</option>`;
          }
          combox.innerHTML = optionList;
        }
      }
    } catch (err) {
      console.error("Error scanning networks:", err);
    }
  }

  setData(data) {
    this.data = data || { ssid: "", password: "" };
    this.updateUI();
  }

  updateUI() {
    const ssid = this.shadowRoot.getElementById(ID.SSID);
    const password = this.shadowRoot.getElementById(ID.PASSWORD);
    const combox = this.shadowRoot.getElementById(ID.SSID_SEL);

    if (ssid) ssid.value = this.data.ssid;
    if (password) password.value = this.data.password;

    if (ssid && combox && ssid.value) {
      utils.toggleField(combox, ssid);
    }
  }

  getData() {
    return {
      ssid: this.shadowRoot.getElementById(ID.SSID).value,
      password: this.shadowRoot.getElementById(ID.PASSWORD).value
    };
  }
}

// Registrar el componente
customElements.define('wifi-component', WifiComponent);