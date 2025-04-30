// Componente para el selector de módem auxiliar
import { ID, baseStyles } from '../constants.js';

export class ModemSelectorComponent extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.auxmodem = "None";
    this.ethernet = {
      mac: "", local_ip: "", mask: "", dns: "",
      gateway: "", use_local_ip: false
    };
    this.gsm = {
      apn: "", user: "", password: ""
    };
  }

  connectedCallback() {
    this.render();
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>${baseStyles}</style>
      <fieldset>
        <legend>Auxiliary Modem</legend>
        <select id="${ID.AUX_MODEM}">
          <option value="None">None</option>
          <option value="GSM">GSM</option>
          <option value="${ID.ETHERNET}">ETHERNET</option>
        </select>
      </fieldset>
      <div id="dynamic_modem"></div>
    `;

    this.setupEventListeners();
  }

  setupEventListeners() {
    const auxModem = this.shadowRoot.getElementById(ID.AUX_MODEM);
    if (auxModem) {
      auxModem.addEventListener('change', (e) => this.onSelectModemChange(e.target));
    }
  }

  onSelectModemChange(select) {
    const dynamicModem = this.shadowRoot.getElementById("dynamic_modem");
    if (!dynamicModem) return;
    
    dynamicModem.innerHTML = "";

    switch (select.value) {
      case 'GSM':
        this.createGsmFields(this.gsm);
        break;
      case ID.ETHERNET:
        this.createEthernetFields(this.ethernet);
        break;
    }
  }

  createEthernetFields(ethernet) {
    const dynamicModem = this.shadowRoot.getElementById("dynamic_modem");
    if (!dynamicModem) return;
    
    const fields = [
      { id: ID.MAC, label: "MAC:", value: ethernet.mac, disabled: true },
      { id: ID.LOCAL_IP, label: "IP:", value: ethernet.local_ip, disabled: !ethernet.use_local_ip },
      { id: ID.MASK, label: "MASK:", value: ethernet.mask, disabled: !ethernet.use_local_ip },
      { id: ID.DNS, label: "DNS:", value: ethernet.dns, disabled: !ethernet.use_local_ip },
      { id: ID.GATEWAY, label: "GATEWAY:", value: ethernet.gateway, disabled: !ethernet.use_local_ip }
    ];

    const fieldset = document.createElement("fieldset");
    fieldset.id = "ethernet";
    
    const legend = document.createElement("legend");
    legend.textContent = "Ethernet";
    fieldset.appendChild(legend);

    fields.forEach(({ id, label, value, disabled }) => {
      const heading = document.createElement("h3");
      heading.textContent = label;
      fieldset.appendChild(heading);

      const input = document.createElement("input");
      input.id = id;
      input.type = "text";
      input.placeholder = id;
      input.value = value;
      input.disabled = disabled;
      fieldset.appendChild(input);
    });

    const label = document.createElement("label");
    const checkbox = document.createElement("input");
    checkbox.id = ID.USE_LOCAL_IP;
    checkbox.type = "checkbox";
    checkbox.className = "smallCheckbox";
    checkbox.checked = ethernet.use_local_ip;
    checkbox.addEventListener('click', (e) => this.onIPCheckboxClick(e.target));
    
    label.appendChild(checkbox);
    label.appendChild(document.createTextNode("Set IP manually"));
    fieldset.appendChild(label);

    dynamicModem.appendChild(fieldset);
  }

  createGsmFields(gsm) {
    const dynamicModem = this.shadowRoot.getElementById("dynamic_modem");
    if (!dynamicModem) return;
    
    const fields = [
      { id: ID.APN, label: "APN:", value: gsm.apn },
      { id: ID.USER, label: "User:", value: gsm.user },
      { id: ID.GSM_PASSWORD, label: "Password:", value: gsm.password }
    ];

    const fieldset = document.createElement("fieldset");
    fieldset.id = "gsm";
    
    const legend = document.createElement("legend");
    legend.textContent = "GSM";
    fieldset.appendChild(legend);

    fields.forEach(({ id, label, value }) => {
      const heading = document.createElement("h3");
      heading.textContent = label;
      fieldset.appendChild(heading);

      const input = document.createElement("input");
      input.id = id;
      input.type = "text";
      input.placeholder = id;
      input.value = value;
      fieldset.appendChild(input);
    });

    dynamicModem.appendChild(fieldset);
  }

  onIPCheckboxClick(checkbox) {
    const inputs = [
      this.shadowRoot.getElementById(ID.LOCAL_IP),
      this.shadowRoot.getElementById(ID.MASK),
      this.shadowRoot.getElementById(ID.DNS),
      this.shadowRoot.getElementById(ID.GATEWAY)
    ];
    
    inputs.forEach(input => {
      if (input) input.disabled = !checkbox.checked;
    });
  }

  setData(data) {
    this.auxmodem = data.auxmodem || "None";
    this.ethernet = data.ethernet || {
      mac: "", local_ip: "", mask: "", dns: "",
      gateway: "", use_local_ip: false
    };
    this.gsm = data.gsm || {
      apn: "", user: "", password: ""
    };
    this.updateUI();
  }

  updateUI() {
    const sel = this.shadowRoot.getElementById(ID.AUX_MODEM);
    if (sel) {
      sel.value = this.auxmodem;
      this.onSelectModemChange(sel);
    }
  }

  getData() {
    const modemType = this.shadowRoot.getElementById(ID.AUX_MODEM).value;
    let modemData = {
      auxmodem: modemType
    };

    if (modemType === ID.ETHERNET) {
      const useLocalIp = this.shadowRoot.getElementById(ID.USE_LOCAL_IP);
      
      modemData.ethernet = {
        mac: this.shadowRoot.getElementById(ID.MAC)?.value || '',
        local_ip: this.shadowRoot.getElementById(ID.LOCAL_IP)?.value || '',
        mask: this.shadowRoot.getElementById(ID.MASK)?.value || '',
        dns: this.shadowRoot.getElementById(ID.DNS)?.value || '',
        gateway: this.shadowRoot.getElementById(ID.GATEWAY)?.value || '',
        use_local_ip: useLocalIp ? useLocalIp.checked : false
      };
    } else if (modemType === 'GSM') {
      modemData.gsm = {
        apn: this.shadowRoot.getElementById(ID.APN)?.value || '',
        user: this.shadowRoot.getElementById(ID.USER)?.value || '',
        password: this.shadowRoot.getElementById(ID.GSM_PASSWORD)?.value || ''
      };
    }

    return modemData;
  }
}

// Registrar el componente
customElements.define('modem-selector-component', ModemSelectorComponent);