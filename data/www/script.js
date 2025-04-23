// HTML IDs
const SSID = "SSID";
const PASSWORD = "PASSWORD";
const tZONE = "TIME_ZONE";
const tSAMPLING = "SAMPLING_TIME";
const DEV_NAME = "DEVICE_NAME";
const DEV_PASS = "DEVICE_PASSWORD";
const HTTP_USER = "HTTP_USERNAME";
const HTTP_PASS = "HTTP_PASSWORD";

const ETHERNET = "ETHERNET";
const MAC = "MAC";
const LOCAL_IP = "LOCAL_IP";
const MASK = "MASK";
const DNS = "DNS";
const GATEWAY = "GATEWAY";
const USE_LOCAL_IP = "USE_LOCAL_IP";

const GSM = "GSM";
const APN = "APN";
const APN_USER = "USER";
const APN_PASS = "GSM_PASSWORD";

const LABEL = "label";
const LABEL_ALARMH = "label_alarmh";
const LABEL_ALARML = "label_alarml";
const DEFAULT_ALARMH_TXT = "Alarm High";
const DEFAULT_ALARML_TXT = "Alarm Low";
const LABEL_GAIN = "label_gain";
const LABEL_OFFSET = "label_offset";
const DEFAULT_GAIN_TXT = "Gain";
const DEFAULT_OFFSET_TXT = "Offset";

const SSID_SEL = "combox";
const AUX_MODEM = "AUXMODEM";

let data = {
    wifi: {
        ssid: "",
        password: "",
    },
    ethernet: {
        mac: "",
        local_ip: "",
        mask: "",
        dns: "",
        gateway: "",
        use_local_ip: false
    },
    gsm: {
        apn: "",
        user: "",
        password: ""
    },
    auxmodem: "None",
    records: [],
    time_zone: 0,
    sampling_time: 0,
    device_name: "",
    device_password: "",
    http_username: "",
    http_password: ""
};

function toggleField(hideObj, showObj) {
    hideObj.disabled = true;
    hideObj.style.display = "none";
    showObj.disabled = false;
    showObj.style.display = "inline";
    showObj.focus();
}

function onChangeSelect(select) {
    if (select.options[select.selectedIndex].value == "customOption") {
        toggleField(select, select.nextSibling);
        select.selectedIndex = "0";
    }
    document.getElementById(SSID).value = select.value;
}

function onChangeInput(input) {
    if (input.value == "") {
        toggleField(input, input.previousSibling);
    }
}

async function saveForm() {
    // Update basic form data
    data = {
        ...data,
        wifi: {
            ssid: document.getElementById(SSID).value,
            password: document.getElementById(PASSWORD).value
        },
        time_zone: parseFloat(document.getElementById(tZONE).value),
        sampling_time: parseInt(document.getElementById(tSAMPLING).value),
        device_name: document.getElementById(DEV_NAME).value,
        device_password: document.getElementById(DEV_PASS).value,
        http_username: document.getElementById(HTTP_USER).value,
        http_password: document.getElementById(HTTP_PASS).value,
        records: [],
        auxmodem: document.getElementById(AUX_MODEM).value
    };

    // Update modem specific data
    const modemHandlers = {
        [ETHERNET]: () => {
            data.ethernet = {
                mac: document.getElementById(MAC).value,
                local_ip: document.getElementById(LOCAL_IP).value,
                mask: document.getElementById(MASK).value,
                dns: document.getElementById(DNS).value,
                gateway: document.getElementById(GATEWAY).value,
                use_local_ip: document.getElementById(USE_LOCAL_IP).checked
            };
        },
        [GSM]: () => {
            data.gsm = {
                apn: document.getElementById(APN).value,
                user: document.getElementById(APN_USER).value,
                password: document.getElementById(APN_PASS).value
            };
        }
    };

    if (modemHandlers[data.auxmodem]) {
        modemHandlers[data.auxmodem]();
    }

    // Update records
    const records = Array.from(document.getElementsByClassName("record-item"));
    const fieldsetElements = Array.from(document.getElementsByClassName("record-fieldset"));

    // Process record items inside each fieldset
    data.records = fieldsetElements.map(fieldset => {
        // Get all record-item inputs inside this fieldset
        const items = fieldset.querySelectorAll('.record-item');
        
        // Get labels from the fieldset
        const labelElement = fieldset.querySelector(`[id^="${LABEL}"]`);
        const alarmhElement = fieldset.querySelector(`[id^="${LABEL_ALARMH}"]`);
        const alarmlElement = fieldset.querySelector(`[id^="${LABEL_ALARML}"]`);
        const gainElement = fieldset.querySelector(`[id^="${LABEL_GAIN}"]`);
        const offsetElement = fieldset.querySelector(`[id^="${LABEL_OFFSET}"]`);
        
        // Build the record object
        const record = {
            label: labelElement ? labelElement.textContent : "",
            label_alarmh: alarmhElement ? alarmhElement.textContent : "",
            label_alarml: alarmlElement ? alarmlElement.textContent : "",
            alarmh: parseFloat(items[0]?.value) || 0,
            alarml: parseFloat(items[1]?.value) || 0,
            gain: parseFloat(items[2]?.value) || 0,
            offset: parseFloat(items[3]?.value) || 0
        };
        
        // Add custom labels if they differ from defaults
        const gainLabel = gainElement ? gainElement.textContent : "";
        const offsetLabel = offsetElement ? offsetElement.textContent : "";
        
        if (gainLabel !== DEFAULT_GAIN_TXT) record.LABEL_GAIN = gainLabel;
        if (offsetLabel !== DEFAULT_OFFSET_TXT) record.LABEL_OFFSET = offsetLabel;
        
        return record;
    });

    try {
        const response = await fetch("/config", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });
        alert(response.ok ? "Saved successfully" : "Error while saving");
    } catch (err) {
        console.log("Error: ", err);
    }
}

setTimeout(async () => {
    try {
        let response = await fetch(`/scan`);
        if (response.status >= 200 && response.status < 400) {
            // Success!
            let data = await response.json();
            document.getElementById(SSID_SEL).innerHTML = "";

            var optionList =
                '<option></option><option value="customOption">[Hidden Network]</option>';
            for (var i = 0; i < data.length; i++) {
                optionList += `<option value="${data[i].ssid}">${data[i].ssid}</option>`;
            }
            document.getElementById(SSID_SEL).innerHTML = optionList;
        }
    } catch (err) {
        console.error("Error  :", err);
    }
}, 1000);

// obtiene el Json data
async function loadData() {
    try {
        const response = await fetch('/config');
        if (response.status < 200 || response.status >= 400) return;

        data = await response.json();
        populateFormFields();
        initializeModemData();
        createAlarmFields();
    } catch (err) {
        console.error("Error loading data:", err);
    }
}

function populateFormFields() {
    document.getElementById(SSID).value = data.wifi.ssid;
    document.getElementById(PASSWORD).value = data.wifi.password;
    document.getElementById(tZONE).value = parseFloat(data.time_zone || 0).toFixed(1);
    document.getElementById(tSAMPLING).value = data.sampling_time;
    document.getElementById(DEV_NAME).value = data.device_name;
    document.getElementById(DEV_PASS).value = data.device_password;
    document.getElementById(HTTP_USER).value = data.http_username;
    document.getElementById(HTTP_PASS).value = data.http_password;

    if (document.getElementById(SSID).value) {
        toggleField(document.getElementById(SSID_SEL), document.getElementById(SSID));
    }
}

function initializeModemData() {
    data.ethernet = data.ethernet || {
        mac: "", local_ip: "", mask: "", dns: "",
        gateway: "", use_local_ip: false
    };

    data.gsm = data.gsm || {
        apn: "", user: "", password: ""
    };

    data.auxmodem = data.auxmodem || "None";
    const sel = document.getElementById(AUX_MODEM);
    sel.value = data.auxmodem;
    onSelectModemChange(sel);
}

function createAlarmFields() {
    const container = document.getElementById("alarms");
    data.records.forEach((item, index) => {
        const fieldset = document.createElement("fieldset");
        fieldset.className = "record-fieldset";
        fieldset.appendChild(Object.assign(document.createElement("legend"), {
            id: LABEL + index,
            textContent: item.label
        }));

        item[LABEL_ALARMH] = item[LABEL_ALARMH] ?? DEFAULT_ALARMH_TXT;
        item[LABEL_ALARML] = item[LABEL_ALARML] ?? DEFAULT_ALARML_TXT;
        item[LABEL_GAIN] = item[LABEL_GAIN] ?? DEFAULT_GAIN_TXT;
        item[LABEL_OFFSET] = item[LABEL_OFFSET] ?? DEFAULT_OFFSET_TXT;

        [
            { id: LABEL_ALARMH + index, label: item.label_alarmh, value: item.alarmh },
            { id: LABEL_ALARML + index, label: item.label_alarml, value: item.alarml },
            { id: LABEL_GAIN + index, label: item.label_gain, value: item.gain },
            { id: LABEL_OFFSET + index, label: item.label_offset, value: item.offset }
        ].forEach(field => {

            if (!field.label) return;

            fieldset.appendChild(Object.assign(document.createElement("h3"), {
                id: field.id,
                textContent: field.label
            }));
            fieldset.appendChild(Object.assign(document.createElement("input"), {
                className: "record-item",
                value: field.value
            }));
        });

        container.appendChild(fieldset);
    });
}

setTimeout(loadData, 3000);

function onIPCheckboxClick(cb) {
    document.getElementById(LOCAL_IP).disabled = !cb.checked;
    document.getElementById(MASK).disabled = !cb.checked;
    document.getElementById(DNS).disabled = !cb.checked;
    document.getElementById(GATEWAY).disabled = !cb.checked;
}

function togglePasswordVisibility(inputId) {

    const visibleIcon = '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="#e3e3e3"><path d="M480-320q75 0 127.5-52.5T660-500q0-75-52.5-127.5T480-680q-75 0-127.5 52.5T300-500q0 75 52.5 127.5T480-320Zm0-72q-45 0-76.5-31.5T372-500q0-45 31.5-76.5T480-608q45 0 76.5 31.5T588-500q0 45-31.5 76.5T480-392Zm0 192q-146 0-266-81.5T40-500q54-137 174-218.5T480-800q146 0 266 81.5T920-500q-54 137-174 218.5T480-200Zm0-300Zm0 220q113 0 207.5-59.5T832-500q-50-101-144.5-160.5T480-720q-113 0-207.5 59.5T128-500q50 101 144.5 160.5T480-280Z"/></svg>';
    const hiddenIcon = '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="#e3e3e3"><path d="m644-428-58-58q9-47-27-88t-93-32l-58-58q17-8 34.5-12t37.5-4q75 0 127.5 52.5T660-500q0 20-4 37.5T644-428Zm128 126-58-56q38-29 67.5-63.5T832-500q-50-101-143.5-160.5T480-720q-29 0-57 4t-55 12l-62-62q41-17 84-25.5t90-8.5q151 0 269 83.5T920-500q-23 59-60.5 109.5T772-302Zm20 246L624-222q-35 11-70.5 16.5T480-200q-151 0-269-83.5T40-500q21-53 53-98.5t73-81.5L56-792l56-56 736 736-56 56ZM222-624q-29 26-53 57t-41 67q50 101 143.5 160.5T480-280q20 0 39-2.5t39-5.5l-36-38q-11 3-21 4.5t-21 1.5q-75 0-127.5-52.5T300-500q0-11 1.5-21t4.5-21l-84-82Zm319 93Zm-151 75Z"/></svg>';

    const input = document.getElementById(inputId);
    const icon = document.getElementById("visibilityIconContainer");

    if (input.type === "password") {
        input.type = "text";
        icon.innerHTML = visibleIcon;
    } else {
        input.type = "password";
        icon.innerHTML = hiddenIcon;
    }
}

function createEthernetFields(ethernet) {
    const fields = [
        { id: MAC, label: "MAC:", value: ethernet.mac, disabled: true },
        { id: LOCAL_IP, label: "IP:", value: ethernet.local_ip, disabled: !ethernet.use_local_ip },
        { id: MASK, label: "MASK:", value: ethernet.mask, disabled: !ethernet.use_local_ip },
        { id: DNS, label: "DNS:", value: ethernet.dns, disabled: !ethernet.use_local_ip },
        { id: GATEWAY, label: "GATEWAY:", value: ethernet.gateway, disabled: !ethernet.use_local_ip }
    ];

    const fieldset = document.createElement("fieldset");
    fieldset.id = "ethernet";
    fieldset.appendChild(Object.assign(document.createElement("legend"), { textContent: "Ethernet" }));

    fields.forEach(({ id, label, value, disabled }) => {
        fieldset.appendChild(Object.assign(document.createElement("h3"), { textContent: label }));
        fieldset.appendChild(Object.assign(document.createElement("input"), {
            id,
            type: "text",
            placeholder: id,
            value,
            disabled
        }));
    });

    const label = document.createElement("label");
    const checkbox = Object.assign(document.createElement("input"), {
        id: USE_LOCAL_IP,
        type: "checkbox",
        className: "smallCheckbox",
        onclick: function () { onIPCheckboxClick(this); },
        checked: ethernet.use_local_ip
    });

    label.append(checkbox, "Set IP manually");
    fieldset.appendChild(label);

    document.getElementById("dynamic_modem").appendChild(fieldset);
}

function createGsmFields(gsm) {
    const fields = [
        { id: APN, label: "APN:", value: gsm.apn },
        { id: APN_USER, label: "User:", value: gsm.user },
        { id: APN_PASS, label: "Password:", value: gsm.password }
    ];

    const fieldset = document.createElement("fieldset");
    fieldset.id = "gsm";
    fieldset.appendChild(Object.assign(document.createElement("legend"), { textContent: "GSM" }));

    fields.forEach(({ id, label, value }) => {
        fieldset.appendChild(Object.assign(document.createElement("h3"), { textContent: label }));
        fieldset.appendChild(Object.assign(document.createElement("input"), {
            id,
            type: "text",
            placeholder: id,
            value
        }));
    });

    document.getElementById("dynamic_modem").appendChild(fieldset);
}

function onSelectModemChange(select) {
    document.getElementById("dynamic_modem").innerHTML = "";

    switch (select.value) {
        case 'GSM':
            createGsmFields(data.gsm);
            break;
        case ETHERNET:
            createEthernetFields(data.ethernet);
            break;
    }
}