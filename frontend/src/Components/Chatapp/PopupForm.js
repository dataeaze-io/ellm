import React, { useState, useEffect, useRef } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faTimes, faInfoCircle } from '@fortawesome/free-solid-svg-icons';
import DatePicker from 'react-datepicker';
import 'react-datepicker/dist/react-datepicker.css';
import Select from "react-select";
import './PopupForm.css';
import axios from 'axios';
import MultiSelectDropdown from '../Admin/Multiselectdropdown';
import { toast } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';

const PopupForm = ({ isOpen, onClose, onSubmit }) => {
  const [subject, setSubject] = useState('');
  const [date, setDate] = useState(null);
  const [file, setFile] = useState(null);
  const [documentType, setDocumentType] = useState('');
  const [sheetname, setSheetnames] = useState([]);
  const [selectedSheetName, setSelectedSheetName] = useState('');
  const [tooltipVisible, setTooltipVisible] = useState(false);
  const [errors, setErrors] = useState({ subject: false, file: false, documentType: false });
  const [fileSizeError, setFileSizeError] = useState(false);
  const [tooltipDateVisible, setTooltipDateVisible] = useState(false); 
  const [tooltipTypeVisible, setTooltipTypeVisible] = useState(false); 
  const [tooltipFileVisible, setTooltipFileVisible] = useState(false);
  const [tooltipRegulatorVisible, setTooltipRegulatorVisible] = useState(false);
  const [regulators, setRegulators] = useState([]);
  const [selectedRegulator, setSelectedRegulator] = useState('');
  const [columns, setColumns] = useState([]);
  const [selectedColumns, setSelectedColumns] = useState([]);
  const [excelFile, setExcelFile] = useState(null);
  const [isUploadDisabled, setIsUploadDisabled] = useState(false);
  const fileInputRef = useRef(null);

  useEffect(() => {
    const fetchRegulators = async () => {
      try {
        const response = await axios.get('/rbac/permitted_regulators');
        setRegulators(response.data.regulators);
      } catch (error) {
        console.error('Error fetching regulators', error);
      }
    };
    
    fetchRegulators();
  }, []);

  const handleFileChange = async (e) => {
    const selectedFile = e.target.files[0];
    setExcelFile(selectedFile);
    setFile(null);
    setSheetnames([]);
    setSelectedSheetName('');

    setErrors({ ...errors, file: false, fileType: false });
    setFileSizeError(false);

    if (selectedFile) {
      const fileType = selectedFile.type;
      const fileSizeInMB = selectedFile.size / (1024 * 1024);

      if (documentType === 'Regulator' && fileType !== 'application/pdf') {
        setErrors({ ...errors, fileType: true });
      } else if (documentType === 'RCM' && fileType !== 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet') {
        setErrors({ ...errors, fileType: true });
      } else if (fileSizeInMB > 5) {
        setFileSizeError(true);
      } else {
        setFile(selectedFile);
        if (documentType === 'RCM') {
          // Fetch column names if RCM file is uploaded
          try {
            const formData = new FormData();
            formData.append('file', selectedFile);
            const response = await axios.post('/upload_doc/get_excel_sheetname', formData, {
              headers: { 'Content-Type': 'multipart/form-data' },
            });
            setSheetnames(response.data.sheet_names);
          } catch (error) {
            console.error('Error fetching columns', error);
          }
        }
      }
    }
  };

  const handleSheetNameChange = (selectedOption) => {
    setSelectedSheetName(selectedOption.value);

    const formData = new FormData();
    formData.append("file", excelFile);
    formData.append("sheet_name", selectedOption.value);

    // Call API to get columns
    axios
      .post("/upload_doc/get_excel_sheet_columns", formData)
      .then((response) => {
        const columns = response.data.columns; 
        console.log(columns)
        const options = columns.map((col) => ({ value: col, label: col }));
        console.log(options)
        setColumns(columns);
        setIsUploadDisabled(false); 
        console.log(columns)
      })
      .catch((error) => {
        console.error("Error fetching columns:", error);
        toast.error(error.response?.data?.error || "Failed to fetch columns. Please try again.");
        setIsUploadDisabled(true);
      });
  };

  const handleColumnChange = (selectedOptions) => {
    setSelectedColumns(selectedOptions);
  };

  const handleDateChange = (selectedDate) => {
    setDate(selectedDate);
  };
    const handleClose = () => {
    fileInputRef.current.value = '';
    setFile(null);
    setSubject('');
    setDate(null);
    setSelectedRegulator('');
    onClose();
  };
  const handleSubmit = (event) => {
    event.preventDefault();

    const newErrors = {
      subject: subject.trim() === '',
      file: file === null,
      documentType: documentType === '',
      regulator: selectedRegulator === '',
    };

    setErrors(newErrors);
    if (Object.values(newErrors).some((error) => error) || fileSizeError) return;

    const formattedDate = date
      ? `${String(date.getDate()).padStart(2, '0')}-${String(date.getMonth() + 1).padStart(2, '0')}-${date.getFullYear()}`
      : '';

    const formData = new FormData();
    formData.append('subject', subject);
    formData.append('date', formattedDate);
    formData.append('regulator', selectedRegulator);
    formData.append('documentType', documentType);
    formData.append('file', file);
    if (documentType === 'RCM') {
      const fileInfo = {
        sheet_name: selectedSheetName,
        column_list: selectedColumns, // Ensure this is an array of selected column names
      };
      formData.append('file_info', JSON.stringify(fileInfo)); // Convert fileInfo to a JSON string
    }
  
    console.log('FormData:', formData);
    onSubmit(formData);

    setSubject('');
    setDate(null);
    setFile(null);
    setSelectedRegulator('');
    setDocumentType('');
    setSheetnames([]);
    setSelectedSheetName('');
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="popup-modal-content">
        <h2>Upload Document</h2>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>
              Subject <span className="required-asterisk">*</span>
              <FontAwesomeIcon
                icon={faInfoCircle}
                onMouseEnter={() => setTooltipVisible(true)}
                onMouseLeave={() => setTooltipVisible(false)}
                className="info-icon"
              />
              {tooltipVisible && <div className="tooltip">Unique subject name for retrieving the document later</div>}
            </label>
            <input
              type="text"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className={`input-field ${errors.subject ? 'input-error' : ''}`}
              required
            />
            {errors.subject && <span className="error-text">Subject is required.</span>}
          </div>
                    <div className="form-group">
         <label className="regulator-label">
            Regulator <span className="required-asterisk">*</span>
               <FontAwesomeIcon
                icon={faInfoCircle}
                className="info-icon"
                onMouseEnter={() => setTooltipRegulatorVisible(true)}
                onMouseLeave={() => setTooltipRegulatorVisible(false)}
              />
              {tooltipRegulatorVisible && (
                <div className="regulator-tooltip">Please select the appropriate regulator for uploading the document.</div>
              )}
            </label>
            <select
              value={selectedRegulator}
              onChange={(e) => setSelectedRegulator(e.target.value)}
              className={`input-field ${errors.regulator ? 'input-error' : ''}`}
              required
            >
              <option value="">-- Select Regulator --</option>
              {regulators.map((regulator, index) => (
                <option key={index} value={regulator}>
                  {regulator}
                </option>
              ))}
            </select>
            {errors.regulator && <span className="error-text">Regulator is required.</span>}
          </div>

          <div className="form-group">
            <label className="date-label">
              Date of Circular
              <FontAwesomeIcon
                icon={faInfoCircle}
                className="info-icon"
                onMouseEnter={() => setTooltipDateVisible(true)}
                onMouseLeave={() => setTooltipDateVisible(false)}
              />
              {tooltipDateVisible && (
                <div className="date-tooltip">Enter the circular date in the format dd-mm-yyyy</div>
              )}
            </label>
            <DatePicker
              selected={date}
              onChange={handleDateChange}
              dateFormat="dd-MM-yyyy"
              placeholderText="dd-mm-yyyy"
              className={`input-field`}
              filterDate={(date) => date <= new Date()} 
            />
            {date && date > new Date() && <span className="error-text">Future dates are not allowed.</span>} 
          </div>

          <div className="form-group">
            <label className="type-label">
              Document Type <span className="required-asterisk">*</span>
              <FontAwesomeIcon
                icon={faInfoCircle}
                className="info-icon"
                onMouseEnter={() => setTooltipTypeVisible(true)}
                onMouseLeave={() => setTooltipTypeVisible(false)}
              />
              {tooltipTypeVisible && (
                <div className="type-tooltip">Select PDF for regulator and excel for RCM</div>
              )}
            </label>
            <select
              value={documentType}
              onChange={(e) => setDocumentType(e.target.value)}
              className={`input-field ${errors.documentType ? 'input-error' : ''}`}
              required
            >
              <option value="">-- Select Document Type --</option>
              <option value="Regulator">Regulator</option>
              <option value="RCM">RCM (excel)</option>
            </select>
            {errors.documentType && <span className="error-text">Document type is required.</span>}
          </div>

          {documentType && (
            <div className="form-group">
              <label>
                {documentType === 'Regulator' ? 'Upload PDF' : 'Upload Excel'} <span className="required-asterisk">*</span>
              </label>
              <input
                ref={fileInputRef}
                type="file"
                accept={documentType === 'Regulator' ? '.pdf' : '.xlsx'}
                onChange={handleFileChange}
                className={`input-field ${errors.file ? 'input-error' : ''}`}
                required
              />
              {errors.fileType && (
                <span className="error-text">
                  {documentType === 'Regulator' ? 'Only PDF files are allowed.' : 'Only Excel files are allowed.'}
                </span>
              )}
              {fileSizeError && <span className="error-text">File size should not exceed 5MB.</span>}
            </div>
          )}

          {documentType === 'RCM' && sheetname.length > 0 && (
            <div className="form-group">
              <label>
                Select SheetName <span className="required-asterisk">*</span>
              </label>
              <select
                value={selectedSheetName}
                onChange={(e) => {
                  const selectedOption = { value: e.target.value }; 
                  // setSelectedSheetName(selectedOption); 
                  handleSheetNameChange(selectedOption); 
                }}
                className="input-field"
                required
              >
                <option value="">-- Select SheetName --</option>
                {sheetname.map((sheetName, index) => (
                  <option key={index} value={sheetName}>
                    {sheetName}
                  </option>
                ))}
              </select>
              {/* {!selectedSheetName && <span className="error-text">Please select a column.</span>} */}
            </div>
          )}

{selectedSheetName && columns.length > 0 && (
  <div className="form-group">
    <label>
      Select Columns <span className="required-asterisk">*</span>
    </label>
    <MultiSelectDropdown
        optionsList={columns} 
        placeholder="-- Select Columns --"
        onSelectionChange={(selectedOptions) => {
          setSelectedColumns(selectedOptions); 
          handleColumnChange(selectedOptions); 
        }}
        selectedOptions={selectedColumns} 
      />

    {/* {!selectedColumns.length && <span className="error-text">Please select at least one column.</span>} */}
  </div>
)}


          <button 
          type="submit" 
           disabled={isUploadDisabled} 
           style={{ backgroundColor: isUploadDisabled ? "#ccc" : "#3f9ba1", cursor: isUploadDisabled ? "not-allowed" : "pointer" }} 
           className="popup-submit-button">
            Upload
          </button>
        </form>
        <FontAwesomeIcon icon={faTimes} onClick={onClose} className="close-icon" />
      </div>
    </div>
  );
};

export default PopupForm;