// Componente para seleccionar el modelo de IoT a utilizar
import { ID, baseStyles } from '../constants.js';

export class ModelComponent extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.data = {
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
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>
        ${baseStyles}
        
        .channel-config {
          border: 1px solid #b0e5ff;
          margin: 10px 0;
          padding: 10px;
          border-radius: 5px;
        }
        
        .channel-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
        }
        
        .channel-header h3 {
          margin: 0;
        }
        
        .channel-enable {
          display: flex;
          align-items: center;
        }
        
        .channel-enable input {
          width: auto;
          height: auto;
          margin: 0 10px;
        }
        
        .channel-content {
          margin-top: 10px;
        }
        
        .form-row {
          display: flex;
          align-items: center;
          margin: 5px 0;
        }
        
        .form-row label {
          width: 150px;
          text-align: right;
          padding-right: 10px;
        }
        
        .form-row input {
          margin: 0;
        }
      </style>
      <fieldset>
        <legend>IoT Model Configuration</legend>
        <h3>Model Type:</h3>
        <select id="${ID.MODEL_TYPE}">
          <option value="temperature" ${this.data.model === 'temperature' ? 'selected' : ''}>Temperature</option>
          <option value="modbus" ${this.data.model === 'modbus' ? 'selected' : ''}>Modbus</option>
          <option value="currentLoop" ${this.data.model === 'currentLoop' ? 'selected' : ''}>4-20mA</option>
        </select>

        <div id="temperature-config" style="display: ${this.data.model === 'temperature' ? 'block' : 'none'}">
          <h3>Sensor Type:</h3>
          <select id="${ID.SENSOR_TYPE}">
            <option value="DHT11" ${this.data.modelConfig.temperature.sensorType === 'DHT11' ? 'selected' : ''}>DHT11</option>
            <option value="DHT22" ${this.data.modelConfig.temperature.sensorType === 'DHT22' ? 'selected' : ''}>DHT22</option>
            <option value="DS18B20" ${this.data.modelConfig.temperature.sensorType === 'DS18B20' ? 'selected' : ''}>DS18B20</option>
          </select>
          <h3>Sensor Pin:</h3>
          <input type="number" id="${ID.SENSOR_PIN}" value="${this.data.modelConfig.temperature.pin}" />
        </div>

        <div id="modbus-config" style="display: ${this.data.model === 'modbus' ? 'block' : 'none'}">
          <h3>Device ID:</h3>
          <input type="number" id="${ID.MODBUS_DEVICE_ID}" value="${this.data.modelConfig.modbus.deviceId}" />
          <h3>Baud Rate:</h3>
          <select id="${ID.MODBUS_BAUD_RATE}">
            <option value="9600" ${this.data.modelConfig.modbus.baudRate === 9600 ? 'selected' : ''}>9600</option>
            <option value="19200" ${this.data.modelConfig.modbus.baudRate === 19200 ? 'selected' : ''}>19200</option>
            <option value="38400" ${this.data.modelConfig.modbus.baudRate === 38400 ? 'selected' : ''}>38400</option>
            <option value="57600" ${this.data.modelConfig.modbus.baudRate === 57600 ? 'selected' : ''}>57600</option>
            <option value="115200" ${this.data.modelConfig.modbus.baudRate === 115200 ? 'selected' : ''}>115200</option>
          </select>
          <h3>Timeout (ms):</h3>
          <input type="number" id="${ID.MODBUS_TIMEOUT}" value="${this.data.modelConfig.modbus.timeout}" />
        </div>

        <div id="currentLoop-config" style="display: ${this.data.model === 'currentLoop' ? 'block' : 'none'}">
          <h3>4-20mA Channels Configuration:</h3>
          
          ${this.data.modelConfig.currentLoop.channels.map((channel, index) => `
            <div class="channel-config">
              <div class="channel-header">
                <div class="channel-enable">
                  <input type="checkbox" id="channel-${index}-enabled" ${channel.enabled ? 'checked' : ''} />
                  <input type="text" id="channel-${index}-name" value="${channel.name}" placeholder="Channel name" style="width: 200px; margin-left: 10px;" />
                </div>
              </div>
              
              <div class="channel-content" style="display: ${channel.enabled ? 'block' : 'none'}">
                <div class="form-row">
                  <label>ADC Pin:</label>
                  <input type="number" id="channel-${index}-pin" value="${channel.pin}" />
                </div>
                <div class="form-row">
                  <label>Minimum Value (4mA):</label>
                  <input type="number" id="channel-${index}-min" value="${channel.minValue}" />
                </div>
                <div class="form-row">
                  <label>Maximum Value (20mA):</label>
                  <input type="number" id="channel-${index}-max" value="${channel.maxValue}" />
                </div>
                <div class="form-row">
                  <label>Calibration Factor:</label>
                  <input type="number" id="channel-${index}-calibration" step="0.01" value="${channel.calibrationFactor}" />
                </div>
              </div>
            </div>
          `).join('')}
        </div>
      </fieldset>
    `;

    this.setupEventListeners();
  }

  setupEventListeners() {
    const modelTypeSelect = this.shadowRoot.getElementById(ID.MODEL_TYPE);
    
    if (modelTypeSelect) {
      modelTypeSelect.addEventListener('change', (e) => {
        const selectedModel = e.target.value;
        const temperatureConfig = this.shadowRoot.getElementById('temperature-config');
        const modbusConfig = this.shadowRoot.getElementById('modbus-config');
        const currentLoopConfig = this.shadowRoot.getElementById('currentLoop-config');
        
        if (temperatureConfig && modbusConfig && currentLoopConfig) {
          temperatureConfig.style.display = selectedModel === 'temperature' ? 'block' : 'none';
          modbusConfig.style.display = selectedModel === 'modbus' ? 'block' : 'none';
          currentLoopConfig.style.display = selectedModel === 'currentLoop' ? 'block' : 'none';
        }
      });
    }
    
    // Configurar event listeners para cada canal
    this.data.modelConfig.currentLoop.channels.forEach((channel, index) => {
      const enableCheckbox = this.shadowRoot.getElementById(`channel-${index}-enabled`);
      const channelContent = enableCheckbox?.closest('.channel-config').querySelector('.channel-content');
      
      if (enableCheckbox && channelContent) {
        enableCheckbox.addEventListener('change', (e) => {
          channelContent.style.display = e.target.checked ? 'block' : 'none';
        });
      }
    });
  }

  setData(data) {
    if (!data) return;
    
    this.data = {
      model: data.model || "modbus",
      modelConfig: {
        temperature: {
          sensorType: data.modelConfig?.temperature?.sensorType || "DHT22",
          pin: data.modelConfig?.temperature?.pin || 4
        },
        modbus: {
          deviceId: data.modelConfig?.modbus?.deviceId || 1,
          baudRate: data.modelConfig?.modbus?.baudRate || 9600,
          timeout: data.modelConfig?.modbus?.timeout || 1000
        },
        currentLoop: {
          channels: Array.isArray(data.modelConfig?.currentLoop?.channels) ? 
            data.modelConfig.currentLoop.channels : 
            [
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
    
    this.updateUI();
  }

  updateUI() {
    const modelTypeSelect = this.shadowRoot.getElementById(ID.MODEL_TYPE);
    const temperatureConfig = this.shadowRoot.getElementById('temperature-config');
    const modbusConfig = this.shadowRoot.getElementById('modbus-config');
    const currentLoopConfig = this.shadowRoot.getElementById('currentLoop-config');
    const sensorTypeSelect = this.shadowRoot.getElementById(ID.SENSOR_TYPE);
    const sensorPinInput = this.shadowRoot.getElementById(ID.SENSOR_PIN);
    const modbusDeviceIdInput = this.shadowRoot.getElementById(ID.MODBUS_DEVICE_ID);
    const modbusBaudRateSelect = this.shadowRoot.getElementById(ID.MODBUS_BAUD_RATE);
    const modbusTimeoutInput = this.shadowRoot.getElementById(ID.MODBUS_TIMEOUT);
    
    if (modelTypeSelect) modelTypeSelect.value = this.data.model;
    
    if (temperatureConfig && modbusConfig && currentLoopConfig) {
      temperatureConfig.style.display = this.data.model === 'temperature' ? 'block' : 'none';
      modbusConfig.style.display = this.data.model === 'modbus' ? 'block' : 'none';
      currentLoopConfig.style.display = this.data.model === 'currentLoop' ? 'block' : 'none';
    }
    
    if (sensorTypeSelect) sensorTypeSelect.value = this.data.modelConfig.temperature.sensorType;
    if (sensorPinInput) sensorPinInput.value = this.data.modelConfig.temperature.pin;
    
    if (modbusDeviceIdInput) modbusDeviceIdInput.value = this.data.modelConfig.modbus.deviceId;
    if (modbusBaudRateSelect) modbusBaudRateSelect.value = this.data.modelConfig.modbus.baudRate;
    if (modbusTimeoutInput) modbusTimeoutInput.value = this.data.modelConfig.modbus.timeout;
    
    // Actualizar los campos de los canales 4-20mA
    this.data.modelConfig.currentLoop.channels.forEach((channel, index) => {
      const enabledCheckbox = this.shadowRoot.getElementById(`channel-${index}-enabled`);
      const nameInput = this.shadowRoot.getElementById(`channel-${index}-name`);
      const pinInput = this.shadowRoot.getElementById(`channel-${index}-pin`);
      const minInput = this.shadowRoot.getElementById(`channel-${index}-min`);
      const maxInput = this.shadowRoot.getElementById(`channel-${index}-max`);
      const calibrationInput = this.shadowRoot.getElementById(`channel-${index}-calibration`);
      const channelContent = enabledCheckbox?.closest('.channel-config').querySelector('.channel-content');
      
      if (enabledCheckbox) enabledCheckbox.checked = channel.enabled;
      if (nameInput) nameInput.value = channel.name;
      if (pinInput) pinInput.value = channel.pin;
      if (minInput) minInput.value = channel.minValue;
      if (maxInput) maxInput.value = channel.maxValue;
      if (calibrationInput) calibrationInput.value = channel.calibrationFactor;
      if (channelContent) channelContent.style.display = channel.enabled ? 'block' : 'none';
    });
  }

  getData() {
    const model = this.shadowRoot.getElementById(ID.MODEL_TYPE).value;
    const channels = [];
    
    // Recolectar datos de los canales 4-20mA si ese modelo está seleccionado
    if (model === 'currentLoop') {
      for (let i = 0; i < 4; i++) {
        const enabledCheckbox = this.shadowRoot.getElementById(`channel-${i}-enabled`);
        const nameInput = this.shadowRoot.getElementById(`channel-${i}-name`);
        const pinInput = this.shadowRoot.getElementById(`channel-${i}-pin`);
        const minInput = this.shadowRoot.getElementById(`channel-${i}-min`);
        const maxInput = this.shadowRoot.getElementById(`channel-${i}-max`);
        const calibrationInput = this.shadowRoot.getElementById(`channel-${i}-calibration`);
        
        channels.push({
          enabled: enabledCheckbox ? enabledCheckbox.checked : false,
          name: nameInput ? nameInput.value : `Channel ${i+1}`,
          pin: pinInput ? parseInt(pinInput.value) : 0,
          minValue: minInput ? parseFloat(minInput.value) : 0,
          maxValue: maxInput ? parseFloat(maxInput.value) : 100,
          calibrationFactor: calibrationInput ? parseFloat(calibrationInput.value) : 1.0
        });
      }
    }
    
    return {
      model: model,
      modelConfig: {
        temperature: {
          sensorType: this.shadowRoot.getElementById(ID.SENSOR_TYPE).value,
          pin: parseInt(this.shadowRoot.getElementById(ID.SENSOR_PIN).value)
        },
        modbus: {
          deviceId: parseInt(this.shadowRoot.getElementById(ID.MODBUS_DEVICE_ID).value),
          baudRate: parseInt(this.shadowRoot.getElementById(ID.MODBUS_BAUD_RATE).value),
          timeout: parseInt(this.shadowRoot.getElementById(ID.MODBUS_TIMEOUT).value)
        },
        currentLoop: {
          channels: channels
        }
      }
    };
  }
}

// Registrar el componente
customElements.define('model-component', ModelComponent);