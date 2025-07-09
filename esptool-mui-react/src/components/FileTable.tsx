import React, { useState, useEffect } from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Button,
  TextField,
  LinearProgress,
  Box,
  IconButton,
} from '@mui/material';
import {
  Add as AddIcon,
  Delete as DeleteIcon,
  Upload as UploadIcon,
} from '@mui/icons-material';

interface FileData {
  data: string;
  address: number;
}

interface FileTableProps {
  fileList: FileData[];
  setFileList: React.Dispatch<React.SetStateAction<FileData[]>>;
  programProgress: { [key: number]: number };
}

interface FileRow {
  id: number;
  address: string;
  file: File | null;
  data: string | null;
}

const FileTable: React.FC<FileTableProps> = ({ fileList, setFileList, programProgress }) => {
  const [rows, setRows] = useState<FileRow[]>([]);
  const [nextId, setNextId] = useState(1);

  // Sync external fileList with internal rows
  useEffect(() => {
    if (fileList.length > 0 && rows.length === 0) {
      const newRows = fileList.map((file, index) => ({
        id: index + 1,
        address: `0x${file.address.toString(16)}`,
        file: null, // External files don't have File object
        data: file.data,
      }));
      setRows(newRows);
      setNextId(fileList.length + 1);
    }
  }, [fileList, rows.length]);

  const handleAddFile = () => {
    const newRow: FileRow = {
      id: nextId,
      address: '0x1000',
      file: null,
      data: null,
    };
    setRows([...rows, newRow]);
    setNextId(nextId + 1);
  };

  const handleRemoveFile = (id: number) => {
    const updatedRows = rows.filter(row => row.id !== id);
    setRows(updatedRows);
    updateFileList(updatedRows);
  };

  const handleAddressChange = (id: number, address: string) => {
    const updatedRows = rows.map(row =>
      row.id === id ? { ...row, address } : row
    );
    setRows(updatedRows);
    updateFileList(updatedRows);
  };

  const handleFileChange = (id: number, event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
      const data = e.target?.result as string;
      const updatedRows = rows.map(row =>
        row.id === id ? { ...row, file, data } : row
      );
      setRows(updatedRows);
      updateFileList(updatedRows);
    };
    reader.readAsBinaryString(file);
  };

  const updateFileList = (updatedRows: FileRow[]) => {
    const validFiles = updatedRows
      .filter(row => row.data && row.address)
      .map(row => ({
        data: row.data!,
        address: parseInt(row.address, 16),
      }));
    setFileList(validFiles);
  };

  return (
    <Box>
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Flash Address</TableCell>
              <TableCell>File</TableCell>
              <TableCell>Progress</TableCell>
              <TableCell>Action</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((row, index) => (
              <TableRow key={row.id}>
                <TableCell>
                  <TextField
                    value={row.address}
                    onChange={(e) => handleAddressChange(row.id, e.target.value)}
                    placeholder="0x1000"
                    size="small"
                    sx={{ width: '120px' }}
                  />
                </TableCell>
                <TableCell>
                  <Button
                    variant="outlined"
                    component="label"
                    size="small"
                    startIcon={<UploadIcon />}
                    color={row.data && !row.file ? "success" : "primary"}
                  >
                    {row.file ? row.file.name : row.data ? `Default Firmware (${row.address})` : 'Select File'}
                    <input
                      type="file"
                      hidden
                      onChange={(e) => handleFileChange(row.id, e)}
                    />
                  </Button>
                </TableCell>
                <TableCell>
                  {programProgress[index] !== undefined && (
                    <Box sx={{ width: '100px' }}>
                      <LinearProgress
                        variant="determinate"
                        value={programProgress[index]}
                      />
                      <Box sx={{ textAlign: 'center', fontSize: '0.75rem' }}>
                        {Math.round(programProgress[index])}%
                      </Box>
                    </Box>
                  )}
                </TableCell>
                <TableCell>
                  <IconButton
                    color="error"
                    onClick={() => handleRemoveFile(row.id)}
                    size="small"
                  >
                    <DeleteIcon />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      
      <Box mt={2}>
        <Button
          variant="outlined"
          startIcon={<AddIcon />}
          onClick={handleAddFile}
        >
          Add File
        </Button>
      </Box>
    </Box>
  );
};

export default FileTable;
