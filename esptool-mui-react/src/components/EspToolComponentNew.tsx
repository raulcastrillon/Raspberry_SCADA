import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Typography,
  Container,
  Alert,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  FormControlLabel,
  Checkbox,
  Card,
  CardContent,
  Grid2 as Grid,
  Divider,
  Chip,
} from '@mui/material';
import {
  ConnectWithoutContact as ConnectIcon,
  LinkOff as DisconnectIcon,
  Delete as EraseIcon,
  Upload as ProgramIcon,
  ContentCopy as CopyIcon,
  RestartAlt as ResetIcon,
  PlayArrow as StartIcon,
  Stop as StopIcon,
} from '@mui/icons-material';
import { Terminal } from 'xterm';
import { ESPLoader, Transport } from 'esptool-js';
import type { FlashOptions, LoaderOptions } from 'esptool-js';
import { serial } from 'web-serial-polyfill';
import CryptoJS from 'crypto-js';
import FileTable from './FileTable';

// Type definitions
interface SerialPort {
  requestPort(options?: Record<string, unknown>): Promise<unknown>;
}

interface NavigatorWithSerial extends Navigator {
  serial?: SerialPort;
}

interface WindowWithSafari extends Window {
  safari?: {
    pushNotification?: unknown;
  };
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const serialLib = (!((navigator as NavigatorWithSerial).serial) && (navigator as any).usb) ? serial : (navigator as NavigatorWithSerial).serial;

interface FileData {
  data: string;
  address: number;
}

const EspToolComponent: React.FC = () => {
  // State management
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [device, setDevice] = useState<any>(null);
  const [transport, setTransport] = useState<Transport | null>(null);
  const [chip, setChip] = useState<string | null>(null);
  const [esploader, setEsploader] = useState<ESPLoader | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isConsoleMode, setIsConsoleMode] = useState(false);
  const [isConsoleClosed, setIsConsoleClosed] = useState(false);
  const [baudrate, setBaudrate] = useState(921600);
  const [consoleBaudrate, setConsoleBaudrate] = useState(115200);
  const [debugLogging, setDebugLogging] = useState(false);
  const [alertMessage, setAlertMessage] = useState('');
  const [alertSeverity, setAlertSeverity] = useState<'error' | 'warning' | 'info' | 'success'>('error');
  const [showAlert, setShowAlert] = useState(false);
  const [fileList, setFileList] = useState<FileData[]>([]);
  const [programProgress, setProgramProgress] = useState<{ [key: number]: number }>({});

  // Terminal setup
  const terminalRef = useRef<Terminal | null>(null);
  const terminalContainerRef = useRef<HTMLDivElement>(null);

  // Initialize terminal
  useEffect(() => {
    if (terminalContainerRef.current && !terminalRef.current) {
      const term = new Terminal({
        cols: 120,
        rows: 40,
        theme: {
          background: '#000000',
          foreground: '#ffffff',
        },
      });
      
      terminalRef.current = term;
      term.open(terminalContainerRef.current);
    }

    return () => {
      if (terminalRef.current) {
        terminalRef.current.dispose();
        terminalRef.current = null;
      }
    };
  }, []);

  // Check Safari browser
  useEffect(() => {
    const windowWithSafari = window as WindowWithSafari;
    const isSafari = /constructor/i.test(window.HTMLElement.toString()) || 
      (function (p: unknown) { 
        return String(p) === "[object SafariRemoteNotification]"; 
      })(!windowWithSafari.safari || (typeof windowWithSafari.safari !== 'undefined' && windowWithSafari.safari.pushNotification));
    
    if (isSafari) {
      showAlertMessage('This tool is not supported on Safari browser!', 'error');
    }
  }, []);

  const espLoaderTerminal = {
    clean() {
      terminalRef.current?.clear();
    },
    writeLine(data: string) {
      terminalRef.current?.writeln(data);
    },
    write(data: string) {
      terminalRef.current?.write(data);
    },
  };

  const showAlertMessage = (message: string, severity: 'error' | 'warning' | 'info' | 'success') => {
    setAlertMessage(message);
    setAlertSeverity(severity);
    setShowAlert(true);
  };

  const hideAlert = () => {
    setShowAlert(false);
  };

  const cleanUp = () => {
    setDevice(null);
    setTransport(null);
    setChip(null);
    setEsploader(null);
    setIsConnected(false);
  };

  const handleConnect = async () => {
    try {
      let currentDevice = device;
      if (currentDevice === null && serialLib) {
        currentDevice = await serialLib.requestPort({});
        setDevice(currentDevice);
      }
      
      const newTransport = new Transport(currentDevice, true);
      setTransport(newTransport);

      const flashOptions: LoaderOptions = {
        transport: newTransport,
        baudrate,
        romBaudrate: 115200,
        terminal: espLoaderTerminal,
        debugLogging,
      };

      const loader = new ESPLoader(flashOptions);
      setEsploader(loader);

      const detectedChip = await loader.main();
      setChip(detectedChip);
      setIsConnected(true);
      
      console.log("Settings done for:", detectedChip);
      showAlertMessage(`Connected to device: ${detectedChip}`, 'success');
    } catch (error: unknown) {
      console.error(error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      terminalRef.current?.writeln(`Error: ${errorMessage}`);
      showAlertMessage(`Connection failed: ${errorMessage}`, 'error');
    }
  };

  const handleDisconnect = async () => {
    try {
      if (transport) {
        await transport.disconnect();
      }
      terminalRef.current?.reset();
      cleanUp();
      hideAlert();
      showAlertMessage('Disconnected successfully', 'info');
    } catch (error: unknown) {
      console.error(error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      showAlertMessage(`Disconnect failed: ${errorMessage}`, 'error');
    }
  };

  const handleErase = async () => {
    if (!esploader) return;
    
    try {
      await esploader.eraseFlash();
      showAlertMessage('Flash erased successfully', 'success');
    } catch (error: unknown) {
      console.error(error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      terminalRef.current?.writeln(`Error: ${errorMessage}`);
      showAlertMessage(`Erase failed: ${errorMessage}`, 'error');
    }
  };

  const handleCopyTrace = async () => {
    if (transport) {
      transport.returnTrace();
    }
  };

  const handleReset = async () => {
    if (!transport) return;
    
    try {
      await transport.setDTR(false);
      await new Promise((resolve) => setTimeout(resolve, 100));
      await transport.setDTR(true);
      showAlertMessage('Device reset', 'info');
    } catch (error: unknown) {
      console.error(error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      showAlertMessage(`Reset failed: ${errorMessage}`, 'error');
    }
  };

  const handleProgram = async () => {
    if (!esploader || fileList.length === 0) {
      showAlertMessage('No files selected for programming', 'warning');
      return;
    }

    try {
      const progressBars: { [key: number]: number } = {};
      
      const flashOptions: FlashOptions = {
        fileArray: fileList,
        flashSize: "keep",
        flashMode: "dio",
        flashFreq: "40m",
        eraseAll: false,
        compress: true,
        reportProgress: (fileIndex: number, written: number, total: number) => {
          const progress = (written / total) * 100;
          progressBars[fileIndex] = progress;
          setProgramProgress({ ...progressBars });
        },
        calculateMD5Hash: (image: string) => CryptoJS.MD5(CryptoJS.enc.Latin1.parse(image)).toString(),
      };

      await esploader.writeFlash(flashOptions);
      await esploader.after();
      showAlertMessage('Programming completed successfully', 'success');
    } catch (error: unknown) {
      console.error(error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      terminalRef.current?.writeln(`Error: ${errorMessage}`);
      showAlertMessage(`Programming failed: ${errorMessage}`, 'error');
    } finally {
      setProgramProgress({});
    }
  };

  const handleConsoleStart = async () => {
    try {
      let currentDevice = device;
      if (currentDevice === null && serialLib) {
        currentDevice = await serialLib.requestPort({});
        setDevice(currentDevice);
      }

      const newTransport = new Transport(currentDevice, true);
      setTransport(newTransport);
      setIsConsoleMode(true);
      setIsConsoleClosed(false);

      await newTransport.connect(consoleBaudrate);

      // Console reading loop
      while (!isConsoleClosed) {
        const readLoop = newTransport.rawRead();
        const { value, done } = await readLoop.next();

        if (done || !value) {
          break;
        }
        terminalRef.current?.write(value);
      }
    } catch (error: unknown) {
      console.error(error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      showAlertMessage(`Console start failed: ${errorMessage}`, 'error');
    }
  };

  const handleConsoleStop = async () => {
    try {
      setIsConsoleClosed(true);
      if (transport) {
        await transport.disconnect();
        await transport.waitForUnlock(1500);
      }
      terminalRef.current?.reset();
      setIsConsoleMode(false);
      cleanUp();
      showAlertMessage('Console stopped', 'info');
    } catch (error: unknown) {
      console.error(error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      showAlertMessage(`Console stop failed: ${errorMessage}`, 'error');
    }
  };

  return (
    <Container maxWidth="xl" sx={{ py: 4 }}>
      {/* Header */}
      <Box textAlign="center" mb={4}>
        <Typography variant="h3" component="h1" gutterBottom>
          <img 
            src="/assets/esp-logo.png" 
            width="48" 
            height="48" 
            style={{ verticalAlign: 'middle', marginRight: '16px' }}
            alt="ESP Logo"
          />
          ESP Tool
        </Typography>
        <Typography variant="h6" color="text.secondary">
          A Serial Flasher utility for Espressif chips
        </Typography>
        
        <Box mt={2}>
          <FormControlLabel
            control={
              <Checkbox
                checked={debugLogging}
                onChange={(e) => setDebugLogging(e.target.checked)}
              />
            }
            label="Show Debug log"
          />
        </Box>
      </Box>

      {/* Alert */}
      {showAlert && (
        <Alert 
          severity={alertSeverity} 
          onClose={hideAlert}
          sx={{ mb: 3 }}
        >
          {alertMessage}
        </Alert>
      )}

      <Grid container spacing={3}>
        {/* Program Section */}
        {!isConsoleMode && (
          <Grid size={12}>
            <Card>
              <CardContent>
                <Typography variant="h5" gutterBottom>
                  Program
                </Typography>
                
                <Box mb={3}>
                  {!isConnected ? (
                    <FormControl sx={{ minWidth: 120, mr: 2 }}>
                      <InputLabel>Baudrate</InputLabel>
                      <Select
                        value={baudrate}
                        label="Baudrate"
                        onChange={(e) => setBaudrate(Number(e.target.value))}
                      >
                        <MenuItem value={921600}>921600</MenuItem>
                        <MenuItem value={460800}>460800</MenuItem>
                        <MenuItem value={230400}>230400</MenuItem>
                        <MenuItem value={115200}>115200</MenuItem>
                      </Select>
                    </FormControl>
                  ) : (
                    <Chip 
                      label={`Connected to device: ${chip}`} 
                      color="success" 
                      sx={{ mr: 2 }}
                    />
                  )}
                </Box>

                <Box mb={3}>
                  <Button
                    variant="contained"
                    startIcon={<ConnectIcon />}
                    onClick={handleConnect}
                    disabled={isConnected}
                    sx={{ mr: 1 }}
                  >
                    Connect
                  </Button>
                  <Button
                    variant="contained"
                    color="info"
                    startIcon={<CopyIcon />}
                    onClick={handleCopyTrace}
                    disabled={!isConnected}
                    sx={{ mr: 1 }}
                  >
                    Copy Trace
                  </Button>
                  <Button
                    variant="contained"
                    color="warning"
                    startIcon={<DisconnectIcon />}
                    onClick={handleDisconnect}
                    disabled={!isConnected}
                    sx={{ mr: 1 }}
                  >
                    Disconnect
                  </Button>
                  <Button
                    variant="contained"
                    color="error"
                    startIcon={<EraseIcon />}
                    onClick={handleErase}
                    disabled={!isConnected}
                  >
                    Erase Flash
                  </Button>
                </Box>

                {isConnected && (
                  <>
                    <Divider sx={{ my: 3 }} />
                    <FileTable
                      fileList={fileList}
                      setFileList={setFileList}
                      programProgress={programProgress}
                    />
                    <Box mt={2}>
                      <Button
                        variant="contained"
                        color="success"
                        startIcon={<ProgramIcon />}
                        onClick={handleProgram}
                        disabled={fileList.length === 0}
                      >
                        Program
                      </Button>
                    </Box>
                  </>
                )}
              </CardContent>
            </Card>
          </Grid>
        )}

        {/* Console Section */}
        {!isConnected && (
          <Grid size={12}>
            <Card>
              <CardContent>
                <Typography variant="h5" gutterBottom>
                  Console
                </Typography>
                
                <Box mb={3}>
                  {!isConsoleMode ? (
                    <FormControl sx={{ minWidth: 120, mr: 2 }}>
                      <InputLabel>Baudrate</InputLabel>
                      <Select
                        value={consoleBaudrate}
                        label="Baudrate"
                        onChange={(e) => setConsoleBaudrate(Number(e.target.value))}
                      >
                        <MenuItem value={115200}>115200</MenuItem>
                        <MenuItem value={74880}>74880</MenuItem>
                      </Select>
                    </FormControl>
                  ) : (
                    <Chip 
                      label={`Console connected at ${consoleBaudrate} baud`} 
                      color="success" 
                      sx={{ mr: 2 }}
                    />
                  )}
                </Box>

                <Box mb={3}>
                  <Button
                    variant="contained"
                    startIcon={<StartIcon />}
                    onClick={handleConsoleStart}
                    disabled={isConsoleMode}
                    sx={{ mr: 1 }}
                  >
                    Start
                  </Button>
                  <Button
                    variant="contained"
                    color="warning"
                    startIcon={<StopIcon />}
                    onClick={handleConsoleStop}
                    disabled={!isConsoleMode}
                    sx={{ mr: 1 }}
                  >
                    Stop
                  </Button>
                  <Button
                    variant="contained"
                    color="info"
                    startIcon={<ResetIcon />}
                    onClick={handleReset}
                    disabled={!isConsoleMode}
                  >
                    Reset
                  </Button>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        )}

        {/* Terminal */}
        <Grid size={12}>
          <Card>
            <CardContent>
              <Typography variant="h5" gutterBottom>
                Terminal
              </Typography>
              <Box
                ref={terminalContainerRef}
                sx={{
                  bgcolor: '#000000',
                  borderRadius: 1,
                  minHeight: '400px',
                  '& .xterm': {
                    padding: '16px',
                  },
                }}
              />
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Container>
  );
};

export default EspToolComponent;
