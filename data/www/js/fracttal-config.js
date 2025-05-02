// Componente principal que coordina todos los componentes como router
import { baseStyles } from './constants.js';

// Importaciones dinámicas - no cargamos todos los componentes por defecto
// para mejorar la velocidad en el microcontrolador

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
    
    // Definir las rutas disponibles
    this.routes = {
      '/': 'home',
      '/wifi': 'wifi',
      '/config': 'config',
      '/admin': 'admin',
      '/modem': 'modem',
      '/alarms': 'alarms',
      '/model': 'model',
    };
    
    // Mantener registro de los componentes cargados
    this.loadedComponents = {};
    
    // Enlaces a los componentes HTML
    this.activeComponent = null;
  }

  connectedCallback() {
    // Cargar datos y renderizar la interfaz inicial
    this.render();
    this.setupRouteHandling();
    this.loadData().then(() => {
      // Navegar a la ruta inicial o a la que esté en la URL
      const path = this.getCurrentPath();
      this.navigateTo(path);
    });
  }
  
  getCurrentPath() {
    // Obtener la ruta actual desde la URL o usar '/' por defecto
    let path = window.location.hash.slice(1);
    if (!path || !this.routes[path]) {
      path = '/';
    }
    return path;
  }
  
  setupRouteHandling() {
    // Manejar cambios en el hash de la URL
    window.addEventListener('hashchange', () => {
      const path = this.getCurrentPath();
      this.navigateTo(path);
    });
  }
  
  async navigateTo(path) {
    // Navegar a la ruta específica
    const routeName = this.routes[path] || 'home';
    
    // Ocultar componente actual si existe
    if (this.activeComponent) {
      this.activeComponentContainer.style.display = 'none';
    }
    
    // Cargar el componente si aún no está cargado
    if (!this.loadedComponents[routeName]) {
      await this.loadComponent(routeName);
    }
    
    // Actualizar URL
    window.location.hash = path;
    
    // Mostrar el componente correspondiente
    this.showComponent(routeName);
  }
  
  async loadComponent(routeName) {
    // Mostrar indicador de carga
    const loadingEl = document.getElementById('loading');
    if (loadingEl) loadingEl.style.display = 'flex';
    
    try {
      switch(routeName) {
        case 'wifi':
          await import('./components/wifi-component.js');
          this.loadedComponents.wifi = true;
          break;
        case 'config':
          await import('./components/config-component.js');
          this.loadedComponents.config = true;
          break;
        case 'admin':
          await import('./components/admin-component.js');
          this.loadedComponents.admin = true;
          break;
        case 'modem':
          await import('./components/modem-selector-component.js');
          this.loadedComponents.modem = true;
          break;
        case 'alarms':
          await import('./components/alarms-component.js');
          this.loadedComponents.alarms = true;
          break;
        case 'model':
          await import('./components/model-component.js');
          this.loadedComponents.model = true;
          break;
        case 'home':
        default:
          // La página principal no necesita cargar componentes adicionales
          this.loadedComponents.home = true;
          break;
      }
    } catch (error) {
      console.error(`Error loading ${routeName} component:`, error);
    } finally {
      // Ocultar indicador de carga
      if (loadingEl) loadingEl.style.display = 'none';
    }
  }
  
  showComponent(routeName) {
    // Limpiar contenido del componente activo
    const contentArea = this.shadowRoot.getElementById('component-container');
    if (!contentArea) return;
    
    // Ocultar todos los componentes
    contentArea.innerHTML = '';
    
    // Crear y mostrar el componente solicitado
    let componentElement;
    
    switch(routeName) {
      case 'wifi':
        componentElement = document.createElement('wifi-component');
        break;
      case 'config':
        componentElement = document.createElement('config-component');
        break;
      case 'admin':
        componentElement = document.createElement('admin-component');
        break;
      case 'modem':
        componentElement = document.createElement('modem-selector-component');
        break;
      case 'alarms':
        componentElement = document.createElement('alarms-component');
        break;
      case 'model':
        componentElement = document.createElement('model-component');
        break;
      case 'home':
      default:
        // Mostrar vista de inicio con la lista de opciones
        componentElement = this.createHomeView();
        break;
    }
    
    // Añadir el componente al contenedor y actualizar el activo
    contentArea.appendChild(componentElement);
    this.activeComponent = routeName;
    this.activeComponentContainer = contentArea;
    
    // Si no es la vista home, añadimos los datos correspondientes
    if (routeName !== 'home') {
      this.updateComponentData(componentElement, routeName);
    }
  }
  
  updateComponentData(component, routeName) {
    // Actualizar el componente con los datos cargados
    switch(routeName) {
      case 'wifi':
        component.setData(this.data.wifi);
        break;
      case 'modem':
        component.setData({
          auxmodem: this.data.auxmodem,
          ethernet: this.data.ethernet,
          gsm: this.data.gsm
        });
        break;
      case 'config':
        component.setData({
          time_zone: this.data.time_zone,
          sampling_time: this.data.sampling_time,
          device_name: this.data.device_name,
          device_password: this.data.device_password
        });
        break;
      case 'alarms':
        component.setData(this.data.records);
        break;
      case 'admin':
        component.setData({
          http_username: this.data.http_username,
          http_password: this.data.http_password
        });
        break;
      case 'model':
        component.setData({
          model: this.data.model,
          modelConfig: this.data.modelConfig
        });
        break;
    }
  }
  
  createHomeView() {
    const homeDiv = document.createElement('div');
    homeDiv.className = 'home-container';
    
    const homeHTML = `
      <h2>Fracttal Configuration</h2>
      <p>Seleccione una sección para configurar:</p>
      <div class="menu-links">
        <a href="#/wifi" class="menu-item">Configuración WiFi</a>
        <a href="#/modem" class="menu-item">Configuración Módem</a>
        <a href="#/config" class="menu-item">Configuración General</a>
        <a href="#/alarms" class="menu-item">Configuración Alarmas</a>
        <a href="#/model" class="menu-item">Configuración Modelo</a>
        <a href="#/admin" class="menu-item">Administración</a>
      </div>
    `;
    
    homeDiv.innerHTML = homeHTML;
    return homeDiv;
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
        display: flex;
        align-items: center;
        padding: 0 10px;
        color: white;
      }
      
      .topnav a {
        color: white;
        text-decoration: none;
        margin-right: 15px;
      }
      
      .topnav a:hover {
        text-decoration: underline;
      }
      
      .home-button {
        background: none;
        border: none;
        color: white;
        font-size: 16px;
        cursor: pointer;
        margin-right: 15px;
      }
      
      .home-button:hover {
        text-decoration: underline;
      }
      
      .ctn-form {
        box-sizing: border-box;
        padding-top: 15px;
        padding-bottom: 10%;
        margin: 5% auto;
        text-align: center;
      }
      
      .home-container {
        text-align: center;
        padding: 20px;
      }
      
      .menu-links {
        display: flex;
        flex-direction: column;
        align-items: center;
        margin-top: 20px;
      }
      
      .menu-item {
        display: inline-block;
        width: 80%;
        max-width: 300px;
        text-align: center;
        background-color: #3367d6;
        color: white;
        padding: 15px;
        margin: 10px 0;
        text-decoration: none;
        border-radius: 5px;
        transition: background-color 0.3s ease;
      }
      
      .menu-item:hover {
        background-color: #2855b3;
      }
      
      .back-button {
        margin: 10px 0;
        padding: 10px 15px;
        background-color: #3367d6;
        color: white;
        border: none;
        border-radius: 5px;
        cursor: pointer;
      }
      
      #save-area {
        margin-top: 20px;
        text-align: center;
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
      <div class="topnav">
        <a href="#/" class="home-button">Inicio</a>
        <span id="section-title">Configuración Fracttal</span>
      </div>
      <div class="ctn">
        <div class="ctn-form">
          <div id="component-container"></div>
          <div id="save-area">
            <button id="saveButton" class="save-button">Guardar</button>
            <button id="backButton" class="back-button">Volver</button>
          </div>
        </div>
      </div>
    `;
    
    // Configurar event listeners
    this.setupEventListeners();
  }
  
  setupEventListeners() {
    const saveButton = this.shadowRoot.getElementById('saveButton');
    const backButton = this.shadowRoot.getElementById('backButton');
    
    if (saveButton) {
      saveButton.addEventListener('click', () => this.saveForm());
    }
    
    if (backButton) {
      backButton.addEventListener('click', () => {
        // Volver a la vista de inicio
        this.navigateTo('/');
      });
    }
  }
  
  async loadData() {
    try {
      const response = await fetch('/config');
      if (response.status < 200 || response.status >= 400) return;

      this.data = await response.json();
    } catch (err) {
      console.error("Error loading data:", err);
    }
  }

  async saveForm() {
    // Recolectar datos del componente activo
    const contentArea = this.shadowRoot.getElementById('component-container');
    if (!contentArea || !contentArea.firstElementChild) return;
    
    const activeComponentElement = contentArea.firstElementChild;
    
    // Verificar qué tipo de componente está activo y obtener sus datos
    let formData = {...this.data}; // Crear una copia de los datos existentes
    
    // Actualizar sólo la parte correspondiente según el componente activo
    switch(this.activeComponent) {
      case 'wifi':
        if (typeof activeComponentElement.getData === 'function') {
          formData.wifi = activeComponentElement.getData();
        }
        break;
      case 'modem':
        if (typeof activeComponentElement.getData === 'function') {
          const modemData = activeComponentElement.getData();
          formData.auxmodem = modemData.auxmodem;
          formData.ethernet = modemData.ethernet;
          formData.gsm = modemData.gsm;
        }
        break;
      case 'config':
        if (typeof activeComponentElement.getData === 'function') {
          const configData = activeComponentElement.getData();
          formData.time_zone = configData.time_zone;
          formData.sampling_time = configData.sampling_time;
          formData.device_name = configData.device_name;
          formData.device_password = configData.device_password;
        }
        break;
      case 'alarms':
        if (typeof activeComponentElement.getData === 'function') {
          formData.records = activeComponentElement.getData();
        }
        break;
      case 'admin':
        if (typeof activeComponentElement.getData === 'function') {
          const adminData = activeComponentElement.getData();
          formData.http_username = adminData.http_username;
          formData.http_password = adminData.http_password;
        }
        break;
      case 'model':
        if (typeof activeComponentElement.getData === 'function') {
          const modelData = activeComponentElement.getData();
          formData.model = modelData.model;
          formData.modelConfig = modelData.modelConfig;
        }
        break;
    }

    try {
      const response = await fetch("/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      });
      
      if (response.ok) {
        alert("Guardado exitosamente");
        // Actualizar los datos locales
        this.data = formData;
      } else {
        alert("Error al guardar");
      }
    } catch (err) {
      console.log("Error: ", err);
      alert("Error de conexión");
    }
  }
}

// Registrar el componente
customElements.define('fracttal-config', FracttalConfig);