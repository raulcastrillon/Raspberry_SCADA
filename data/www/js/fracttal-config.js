// Componente principal que coordina todos los componentes
import { baseStyles } from './constants.js';
import './components/wifi-component.js';
import './components/config-component.js';
import './components/admin-component.js';
import './components/modem-selector-component.js';
import './components/alarms-component.js';
import './components/model-component.js';

export class FracttalConfig extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    
    // Datos iniciales
    this.data = {
      wifi: { ssid: "", password: "" },
      ethernet: {
        mac: "", local_ip: "", mask: "", dns: "",
        gateway: "", use_local_ip: false
      },
      gsm: { apn: "", user: "", password: "" },
      auxmodem: "None",
      records: [],
      time_zone: 0,
      sampling_time: 0,
      device_name: "",
      device_password: "",
      http_username: "",
      http_password: "",
      model: "modbus",
      modelConfig: {
        temperature: {
          sensorType: "DHT22",
          pin: 4
        },
        modbus: {
          deviceId: 1,
          baudRate: 9600,
          timeout: 1000
        },
        currentLoop: {
          channels: [
            {
              enabled: true,
              pin: 34,
              minValue: 0,
              maxValue: 100,
              calibrationFactor: 1.0,
              name: "Channel 1"
            },
            {
              enabled: false,
              pin: 35,
              minValue: 0,
              maxValue: 100,
              calibrationFactor: 1.0,
              name: "Channel 2"
            },
            {
              enabled: false,
              pin: 36,
              minValue: 0,
              maxValue: 100,
              calibrationFactor: 1.0,
              name: "Channel 3"
            },
            {
              enabled: false,
              pin: 39,
              minValue: 0,
              maxValue: 100,
              calibrationFactor: 1.0,
              name: "Channel 4"
            }
          ]
        }
      }
    };
  }

  connectedCallback() {
    this.render();
    setTimeout(() => this.loadData(), 3000);
  }
  
  render() {
    const style = `
      ${baseStyles}
      
      .ctn {
        margin: 0 auto;
        margin-top: 60px;
        margin-bottom: 60px;
        max-width: 500px;
      }
      
      .topnav {
        position: fixed;
        top: 0;
        left: 0;
        z-index: 9999;
        width: 100%;
        height: 50px;
        background-color: #3367d6;
      }
      
      .ctn-form {
        box-sizing: border-box;
        padding-top: 15px;
        padding-bottom: 10%;
        margin: 5% auto;
        text-align: center;
      }
      
      .ctn-form h3 {
        text-align: left;
        margin-left: 40px;
      }
      
      .try-again {
        color: #f2f2f2;
        text-decoration: underline;
        cursor: pointer;
      }
      
      /*Media Querie*/
      @media only screen and (min-width: 150px) and (max-width: 530px) {
        .ctn-form h3 {
          text-align: center;
          margin: 0;
        }
      
        .save-button {
          margin-bottom: 10px;
        }
      }
    `;
    
    this.shadowRoot.innerHTML = `
      <style>${style}</style>
      <div class="topnav"></div>
      <div class="ctn">
        <div class="ctn-form">
          <wifi-component></wifi-component>
          <modem-selector-component></modem-selector-component>
          <config-component></config-component>
          <alarms-component></alarms-component>
          <admin-component></admin-component>
          <model-component></model-component>
        </div>
        <button id="saveButton">Save</button>
      </div>
    `;
    
    // Configurar event listeners
    this.setupEventListeners();
  }
  
  setupEventListeners() {
    const saveButton = this.shadowRoot.getElementById('saveButton');
    
    if (saveButton) {
      saveButton.addEventListener('click', () => this.saveForm());
    }
  }
  
  async loadData() {
    try {
      const response = await fetch('/config');
      if (response.status < 200 || response.status >= 400) return;

      this.data = await response.json();
      this.updateAllComponents();
    } catch (err) {
      console.error("Error loading data:", err);
    }
  }

  updateAllComponents() {
    // Actualizar componentes con los datos cargados
    const wifiComponent = this.shadowRoot.querySelector('wifi-component');
    const modemComponent = this.shadowRoot.querySelector('modem-selector-component');
    const configComponent = this.shadowRoot.querySelector('config-component');
    const alarmsComponent = this.shadowRoot.querySelector('alarms-component');
    const adminComponent = this.shadowRoot.querySelector('admin-component');
    const modelComponent = this.shadowRoot.querySelector('model-component');

    if (wifiComponent) wifiComponent.setData(this.data.wifi);
    
    if (modemComponent) {
      modemComponent.setData({
        auxmodem: this.data.auxmodem,
        ethernet: this.data.ethernet,
        gsm: this.data.gsm
      });
    }
    
    if (configComponent) {
      configComponent.setData({
        time_zone: this.data.time_zone,
        sampling_time: this.data.sampling_time,
        device_name: this.data.device_name,
        device_password: this.data.device_password
      });
    }
    
    if (alarmsComponent) alarmsComponent.setData(this.data.records);
    
    if (adminComponent) {
      adminComponent.setData({
        http_username: this.data.http_username,
        http_password: this.data.http_password
      });
    }

    if (modelComponent) {
      modelComponent.setData({
        model: this.data.model,
        modelConfig: this.data.modelConfig
      });
    }
  }

  async saveForm() {
    // Recolectar datos de todos los componentes
    const wifiComponent = this.shadowRoot.querySelector('wifi-component');
    const modemComponent = this.shadowRoot.querySelector('modem-selector-component');
    const configComponent = this.shadowRoot.querySelector('config-component');
    const alarmsComponent = this.shadowRoot.querySelector('alarms-component');
    const adminComponent = this.shadowRoot.querySelector('admin-component');
    const modelComponent = this.shadowRoot.querySelector('model-component');

    // Construir objeto de datos completo
    const formData = {
      wifi: wifiComponent ? wifiComponent.getData() : this.data.wifi,
      records: alarmsComponent ? alarmsComponent.getData() : this.data.records,
      http_username: "",
      http_password: "",
      model: this.data.model,
      modelConfig: this.data.modelConfig
    };

    // Añadir datos del componente de administración
    if (adminComponent) {
      const adminData = adminComponent.getData();
      formData.http_username = adminData.http_username;
      formData.http_password = adminData.http_password;
    }

    // Añadir datos del componente de configuración
    if (configComponent) {
      const configData = configComponent.getData();
      formData.time_zone = configData.time_zone;
      formData.sampling_time = configData.sampling_time;
      formData.device_name = configData.device_name;
      formData.device_password = configData.device_password;
    }

    // Añadir datos del componente de módem
    if (modemComponent) {
      const modemData = modemComponent.getData();
      formData.auxmodem = modemData.auxmodem;
      
      if (modemData.ethernet) {
        formData.ethernet = modemData.ethernet;
      }
      
      if (modemData.gsm) {
        formData.gsm = modemData.gsm;
      }
    }

    // Añadir datos del componente de modelo
    if (modelComponent) {
      const modelData = modelComponent.getData();
      formData.model = modelData.model;
      formData.modelConfig = modelData.modelConfig;
    }

    try {
      const response = await fetch("/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      });
      
      alert(response.ok ? "Saved successfully" : "Error while saving");
    } catch (err) {
      console.log("Error: ", err);
    }
  }
}

// Registrar el componente
customElements.define('fracttal-config', FracttalConfig);