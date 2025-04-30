// Componente para la configuración general
import { ID, baseStyles } from '../constants.js';

export class ConfigComponent extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.data = {
      time_zone: 0,
      sampling_time: 0,
      device_name: "",
      device_password: "",
    };
  }

  connectedCallback() {
    this.render();
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>${baseStyles}</style>
      <fieldset>
        <legend>Configuration</legend>
        <h3>Time Zone:</h3>
        <select name="ciudad1" size="1" id="${ID.TIME_ZONE}">
          <option value="-12.0">(GMT -12:00) Eniwetok, Kwajalein</option>
          <option value="-11.0">(GMT -11:00) Midway Island, Samoa</option>
          <option value="-10.0">(GMT -10:00) Hawaii</option>
          <option value="-9.0">(GMT -9:00) Alaska</option>
          <option value="-8.0">(GMT -8:00) Pacific Time (US &amp; Canada)</option>
          <option value="-7.0">(GMT -7:00) Mountain Time (US &amp; Canada)</option>
          <option value="-6.0">(GMT -6:00) Central Time (US &amp; Canada), Mexico City</option>
          <option value="-5.0">(GMT -5:00) Eastern Time (US &amp; Canada), Bogota, Lima</option>
          <option value="-4.0">(GMT -4:00) Atlantic Time (Canada), Caracas, La Paz</option>
          <option value="-3.5">(GMT -3:30) Newfoundland</option>
          <option value="-3.0">(GMT -3:00) Brazil, Buenos Aires, Georgetown</option>
          <option value="-2.0">(GMT -2:00) Mid-Atlantic</option>
          <option value="-1.0">(GMT -1:00 hour) Azores, Cape Verde Islands</option>
          <option value="0.0">(GMT) Western Europe Time, London, Lisbon, Casablanca</option>
          <option value="1.0">(GMT +1:00 hour) Brussels, Copenhagen, Madrid, Paris</option>
          <option value="2.0">(GMT +2:00) Kaliningrad, South Africa</option>
          <option value="3.0">(GMT +3:00) Baghdad, Riyadh, Moscow, St. Petersburg</option>
          <option value="3.5">(GMT +3:30) Tehran</option>
          <option value="4.0">(GMT +4:00) Abu Dhabi, Muscat, Baku, Tbilisi</option>
          <option value="4.5">(GMT +4:30) Kabul</option>
          <option value="5.0">(GMT +5:00) Ekaterinburg, Islamabad, Karachi, Tashkent</option>
          <option value="5.5">(GMT +5:30) Bombay, Calcutta, Madras, New Delhi</option>
          <option value="5.75">(GMT +5:45) Kathmandu</option>
          <option value="6.0">(GMT +6:00) Almaty, Dhaka, Colombo</option>
          <option value="7.0">(GMT +7:00) Bangkok, Hanoi, Jakarta</option>
          <option value="8.0">(GMT +8:00) Beijing, Perth, Singapore, Hong Kong</option>
          <option value="9.0">(GMT +9:00) Tokyo, Seoul, Osaka, Sapporo, Yakutsk</option>
          <option value="9.5">(GMT +9:30) Adelaide, Darwin</option>
          <option value="10.0">(GMT +10:00) Eastern Australia, Guam, Vladivostok</option>
          <option value="11.0">(GMT +11:00) Magadan, Solomon Islands, New Caledonia</option>
          <option value="12.0">(GMT +12:00) Auckland, Wellington, Fiji, Kamchatka</option>
        </select>

        <h3>Sampling:</h3>
        <input type="text" id="${ID.SAMPLING_TIME}" />

        <h3>Name:</h3>
        <input type="text" id="${ID.DEVICE_NAME}" />
        <h3>API:</h3>
        <input type="text" id="${ID.DEVICE_PASSWORD}" />
      </fieldset>
    `;
  }

  setData(data) {
    this.data = data || {
      time_zone: 0,
      sampling_time: 0,
      device_name: "",
      device_password: "",
    };
    this.updateUI();
  }

  updateUI() {
    const timeZone = this.shadowRoot.getElementById(ID.TIME_ZONE);
    const samplingTime = this.shadowRoot.getElementById(ID.SAMPLING_TIME);
    const deviceName = this.shadowRoot.getElementById(ID.DEVICE_NAME);
    const devicePassword = this.shadowRoot.getElementById(ID.DEVICE_PASSWORD);

    if (timeZone) timeZone.value = parseFloat(this.data.time_zone || 0).toFixed(1);
    if (samplingTime) samplingTime.value = this.data.sampling_time;
    if (deviceName) deviceName.value = this.data.device_name;
    if (devicePassword) devicePassword.value = this.data.device_password;
  }

  getData() {
    return {
      time_zone: parseFloat(this.shadowRoot.getElementById(ID.TIME_ZONE).value),
      sampling_time: parseInt(this.shadowRoot.getElementById(ID.SAMPLING_TIME).value),
      device_name: this.shadowRoot.getElementById(ID.DEVICE_NAME).value,
      device_password: this.shadowRoot.getElementById(ID.DEVICE_PASSWORD).value
    };
  }
}

// Registrar el componente
customElements.define('config-component', ConfigComponent);