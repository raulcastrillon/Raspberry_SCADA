// Constantes compartidas para la aplicación FracttalConfig
export const ID = {
  SSID: "SSID",
  PASSWORD: "PASSWORD",
  TIME_ZONE: "TIME_ZONE",
  SAMPLING_TIME: "SAMPLING_TIME",
  DEVICE_NAME: "DEVICE_NAME",
  DEVICE_PASSWORD: "DEVICE_PASSWORD",
  HTTP_USERNAME: "HTTP_USERNAME",
  HTTP_PASSWORD: "HTTP_PASSWORD",
  ETHERNET: "ETHERNET",
  MAC: "MAC",
  LOCAL_IP: "LOCAL_IP",
  MASK: "MASK",
  DNS: "DNS",
  GATEWAY: "GATEWAY",
  USE_LOCAL_IP: "USE_LOCAL_IP",
  GSM: "GSM",
  APN: "APN",
  USER: "USER",
  GSM_PASSWORD: "GSM_PASSWORD",
  LABEL: "label",
  LABEL_ALARMH: "label_alarmh",
  LABEL_ALARML: "label_alarml",
  LABEL_GAIN: "label_gain",
  LABEL_OFFSET: "label_offset",
  SSID_SEL: "combox",
  AUX_MODEM: "AUXMODEM",
  // Identificadores para el componente de modelo
  MODEL_TYPE: "MODEL_TYPE",
  SENSOR_TYPE: "SENSOR_TYPE",
  SENSOR_PIN: "SENSOR_PIN",
  MODBUS_DEVICE_ID: "MODBUS_DEVICE_ID",
  MODBUS_BAUD_RATE: "MODBUS_BAUD_RATE",
  MODBUS_TIMEOUT: "MODBUS_TIMEOUT",
  // Nuevos identificadores para el modelo 4-20mA
  CURRENT_PIN: "CURRENT_PIN",
  CURRENT_MIN_VALUE: "CURRENT_MIN_VALUE",
  CURRENT_MAX_VALUE: "CURRENT_MAX_VALUE",
  CURRENT_CALIBRATION: "CURRENT_CALIBRATION"
};

export const DEFAULT_TEXTS = {
  ALARMH_TXT: "Alarm High",
  ALARML_TXT: "Alarm Low",
  GAIN_TXT: "Gain",
  OFFSET_TXT: "Offset"
};

// Estilos base compartidos para todos los componentes
export const baseStyles = `
  :host {
    display: block;
    font-family: Arial, Helvetica, sans-serif;
  }
  
  h1, h2, h3, h4, h5, h6, a {
    margin: 0;
    padding: 0;
  }
  
  legend {
    color: #39c;
    font-style: italic;
    padding-left: 12px;
    padding-right: 12px;
  }
  
  fieldset {
    margin-inline-start: 2px;
    margin-inline-end: 2px;
    margin-top: 12px;
    border: 1px solid #b0e5ff;
    padding: 12px;
    text-align: left;
    -moz-border-radius: 8px;
    border-radius: 8px;
  }
  
  input, select {
    max-width: 400px;
    width: 80%;
    line-height: 3em;
    font-family: "Ubuntu", sans-serif;
    margin: 1em 2em;
    border-radius: 5px;
    border: 2px solid #f2f2f2;
    outline: none;
    padding-left: 10px;
    background-color: white;
    height: 40px;
  }
  
  button {
    height: 30px;
    width: 100px;
    background: #39c;
    border: 1px solid #f2f2f2;
    border-radius: 20px;
    color: #f2f2f2;
    text-transform: uppercase;
    font-family: "Ubuntu", sans-serif;
    cursor: pointer;
    transition: background-color 0.3s ease;
  }
  
  button:hover {
    background-color: #2980b9;
  }
  
  .smallCheckbox {
    width: 15px;
    height: 15px;
  }
  
  .password-container {
    position: relative;
    display: inline-block;
    width: 100%;
  }
  
  .btn-toggle-password {
    position: absolute;
    right: 10px;
    top: 50%;
    transform: translateY(-50%);
    border: none;
    background: none;
    cursor: pointer;
    color: #666;
    padding: 0;
    width: auto;
    height: auto;
  }
  
  .btn-toggle-password:hover {
    background: none;
    color: #333;
  }
`;