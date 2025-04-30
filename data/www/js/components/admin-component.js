// Componente para la administración
import { ID, baseStyles } from '../constants.js';

export class AdminComponent extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.data = {
      http_username: "",
      http_password: ""
    };
  }

  connectedCallback() {
    this.render();
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>${baseStyles}</style>
      <fieldset>
        <legend>Admin</legend>
        <h3>Username:</h3>
        <input type="text" id="${ID.HTTP_USERNAME}" placeholder="user" /><br />
        <h3>Password:</h3>
        <input type="password" id="${ID.HTTP_PASSWORD}" placeholder="Password" />
      </fieldset>
    `;
  }

  setData(data) {
    this.data = data || {
      http_username: "",
      http_password: ""
    };
    this.updateUI();
  }

  updateUI() {
    const httpUser = this.shadowRoot.getElementById(ID.HTTP_USERNAME);
    const httpPassword = this.shadowRoot.getElementById(ID.HTTP_PASSWORD);

    if (httpUser) httpUser.value = this.data.http_username;
    if (httpPassword) httpPassword.value = this.data.http_password;
  }

  getData() {
    return {
      http_username: this.shadowRoot.getElementById(ID.HTTP_USERNAME).value,
      http_password: this.shadowRoot.getElementById(ID.HTTP_PASSWORD).value
    };
  }
}

// Registrar el componente
customElements.define('admin-component', AdminComponent);