// Componente para la configuración de alarmas
import { ID, DEFAULT_TEXTS, baseStyles } from '../constants.js';

export class AlarmsComponent extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.records = [];
  }

  connectedCallback() {
    this.render();
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>${baseStyles}</style>
      <div id="alarms"></div>
    `;
    this.createAlarmFields();
  }

  createAlarmFields() {
    const container = this.shadowRoot.getElementById("alarms");
    if (!container || !this.records) return;
    
    container.innerHTML = '';
    
    this.records.forEach((item, index) => {
      const fieldset = document.createElement("fieldset");
      fieldset.className = "record-fieldset";
      
      const legend = document.createElement("legend");
      legend.id = ID.LABEL + index;
      legend.textContent = item.label;
      fieldset.appendChild(legend);

      // Configurar valores predeterminados para etiquetas
      item.label_alarmh = item.label_alarmh ?? DEFAULT_TEXTS.ALARMH_TXT;
      item.label_alarml = item.label_alarml ?? DEFAULT_TEXTS.ALARML_TXT;
      item.label_gain = item.label_gain ?? DEFAULT_TEXTS.GAIN_TXT;
      item.label_offset = item.label_offset ?? DEFAULT_TEXTS.OFFSET_TXT;

      const fields = [
        { id: ID.LABEL_ALARMH + index, label: item.label_alarmh, value: item.alarmh },
        { id: ID.LABEL_ALARML + index, label: item.label_alarml, value: item.alarml },
        { id: ID.LABEL_GAIN + index, label: item.label_gain, value: item.gain },
        { id: ID.LABEL_OFFSET + index, label: item.label_offset, value: item.offset }
      ];

      fields.forEach(field => {
        if (!field.label) return;

        const heading = document.createElement("h3");
        heading.id = field.id;
        heading.textContent = field.label;
        fieldset.appendChild(heading);

        const input = document.createElement("input");
        input.className = "record-item";
        input.value = field.value;
        fieldset.appendChild(input);
      });

      container.appendChild(fieldset);
    });
  }

  setData(records) {
    this.records = records || [];
    this.createAlarmFields();
  }

  getData() {
    const fieldsetElements = Array.from(this.shadowRoot.querySelectorAll(".record-fieldset"));
    
    return fieldsetElements.map(fieldset => {
      // Obtener todos los elementos record-item dentro de este fieldset
      const items = fieldset.querySelectorAll('.record-item');
      
      // Obtener etiquetas del fieldset
      const labelElement = fieldset.querySelector(`[id^="${ID.LABEL}"]`);
      const alarmhElement = fieldset.querySelector(`[id^="${ID.LABEL_ALARMH}"]`);
      const alarmlElement = fieldset.querySelector(`[id^="${ID.LABEL_ALARML}"]`);
      const gainElement = fieldset.querySelector(`[id^="${ID.LABEL_GAIN}"]`);
      const offsetElement = fieldset.querySelector(`[id^="${ID.LABEL_OFFSET}"]`);
      
      // Construir el objeto record
      const record = {
        label: labelElement ? labelElement.textContent : "",
        label_alarmh: alarmhElement ? alarmhElement.textContent : "",
        label_alarml: alarmlElement ? alarmlElement.textContent : "",
        alarmh: parseFloat(items[0]?.value) || 0,
        alarml: parseFloat(items[1]?.value) || 0,
        gain: parseFloat(items[2]?.value) || 0,
        offset: parseFloat(items[3]?.value) || 0
      };
      
      // Añadir etiquetas personalizadas si difieren de los valores predeterminados
      const gainLabel = gainElement ? gainElement.textContent : "";
      const offsetLabel = offsetElement ? offsetElement.textContent : "";
      
      if (gainLabel !== DEFAULT_TEXTS.GAIN_TXT) record.label_gain = gainLabel;
      if (offsetLabel !== DEFAULT_TEXTS.OFFSET_TXT) record.label_offset = offsetLabel;
      
      return record;
    });
  }
}

// Registrar el componente
customElements.define('alarms-component', AlarmsComponent);