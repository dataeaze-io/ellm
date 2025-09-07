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
import config from '../../config';

const PopupForm = ({ isOpen, onClose, onSubmit }) => {
  const [subject, setSubject] = useState('');
  const [date, setDate] = useState(null);
  const [file, setFile] = useState(null);
  const [documentType, setDocumentType] = useState('');
  const [sheetname, setSheetnames] = useState([]);
  const [selectedSheetName, setSelectedSheetName] = useState('');
  const [tooltipVisible, setTooltipVisible] = useState(false);
  const [headertooltipVisible, setHeaderTooltipVisible] = useState(false);
  const [sheetnametooltipVisible, setSheetnameTooltipVisible] = useState(false);
  const [columntooltipVisible, setColumnTooltipVisible] = useState(false);
  const [errors, setErrors] = useState({ subject: false, file: false, documentType: false });
  const [fileSizeError, setFileSizeError] = useState(false);
  const [tooltipDateVisible, setTooltipDateVisible] = useState(false); 
  const [tooltipTypeVisible, setTooltipTypeVisible] = useState(false); 
  const [tooltipFileVisible, setTooltipFileVisible] = useState(false);
  const [tooltipRegulatorVisible, setTooltipRegulatorVisible] = useState(false);
  const [regulators, setRegulators] = useState([]);
  const [selectedRegulator, setSelectedRegulator] = useState('');
  const [selectedHeader, setSelectedHeader] = useState('');
  const [columns, setColumns] = useState([]);
  const [selectedColumns, setSelectedColumns] = useState([]);
  const [excelFile, setExcelFile] = useState(null);
  const [isUploadDisabled, setIsUploadDisabled] = useState(true);
  const [fileType, setFileType] = useState(null);
  const [isLoading, setLoading] = useState(false);

  const fileInputRef = useRef(null);

  useEffect(() => {
    const fetchRegulators = async () => {
      try {
        const response = await axios.get(config.PERMITTED_REGULATOR);
        setRegulators(response.data.regulators);
      } catch (error) {
        console.error('Error fetching regulators', error);
      }
    };
    
    fetchRegulators();
  }, []);

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    setLoading(true);

    const formData = new FormData();
    formData.append("file", file);

    try {
        const response = await fetch(config.UPLOAD_FILE_TYPE, {
            method: "POST",
            body: formData,
            credentials: "include"  // make sure session cookies are sent
        });

        if (response.status === 401) {
            // Session expired handling
            setLoading(false);
            const errorResponse = await response.json();

            if (window.confirm("Session expired. Please log in again. Click OK to log out.")) {
                const authTypeResponse = await fetch(config.LOGOUT_API, {
                    method: "POST",
                    credentials: "include",
                });

                if (!authTypeResponse.ok) {
                    throw new Error("Failed to get authentication type");
                }

                const authTypeData = await authTypeResponse.json();
                const authType = authTypeData.authentication_type;

                let logoutUrl;
                if (authType === "Microsoft") {
                    logoutUrl = "/microsoft/logout";
                } else if (authType === "Google") {
                    logoutUrl = "/google/logout";
                } else {
                    throw new Error("Unknown authentication type");
                }

                const logoutResponse = await fetch(logoutUrl, {
                    method: "GET",
                    credentials: "include",
                });

                if (logoutResponse.ok) {
                    window.location.href = "/";
                } else {
                    console.error("Logout failed:", logoutResponse);
                }
            }
            return; // stop further execution
        }

        const data = await response.json();

        setExcelFile(file);  
        setSheetnames([]);
        setSelectedSheetName('');
        setErrors({ ...errors, file: false, fileType: false });
        setFileSizeError(false);

        const fileSizeInMB = file.size / (1024 * 1024);

        if (data.file_type === "pdf") {
            setFileType("pdf");
            setFile(file); 
        } else if (data.file_type === "excel") {
            setFileType("excel");

            if (fileSizeInMB > 5) {
                setFileSizeError(true);
            } else {
                setFile(file);
                try {
                    const formData = new FormData();
                    formData.append("file", file);
                    const response = await axios.post(config.GET_EXCEL_SHEETNAME, formData, {
                        headers: { "Content-Type": "multipart/form-data" },
                        withCredentials: true
                    });

                    if (response.status === 401) {
                        // Reuse session expired handler here too if needed
                        return;
                    }

                    setSheetnames(response.data.sheet_names);
                } catch (error) {
                    console.error("Error fetching sheet names", error);
                }
            }
        } else if (data.file_type === "word") {  // <-- NEW SUPPORT
            setFileType("word");
            setFile(file);

            if (fileSizeInMB > 5) {
                setFileSizeError(true);
            }
        }
        } catch (error) {
            console.error("Error uploading file:", error);
        } finally {
            setLoading(false);
        }
  };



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
          try {
            const formData = new FormData();
            formData.append('file', selectedFile);
            const response = await axios.post(config.GET_EXCEL_SHEETNAME, formData, {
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
  };

  const handleHeaderChange = (e) => {
    setLoading(true); 
    const newHeader = e.target.value;
    setSelectedHeader(newHeader);

    if (selectedSheetName) {
        const formData = new FormData();
        formData.append("file", excelFile);
        formData.append("header", newHeader);
        formData.append("sheet_name", selectedSheetName);

        axios
          .post(config.GET_EXCEL_SHEETNAME_COLUMNS, formData)
          .then((response) => {
            const columns = response.data.columns;
            setColumns(columns);
            setIsUploadDisabled(false);
          })
          .catch((error) => {
            console.error("Error fetching columns:", error);
            toast.error(error.response?.data?.error || "Failed to fetch columns. Please try again.");
            setIsUploadDisabled(true);
          })
          .finally(() => {
            setLoading(false); 
          });
    } else {
        setLoading(false); 
    }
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
    if (!file) {
      setFile(excelFile);  
    }
    const newErrors = {
        subject: (fileType === 'pdf' || fileType === 'word') && subject.trim() === '',
        file: file === null,
        regulator: (fileType === 'pdf' || fileType === 'word') && selectedRegulator === '',
        sheetName: fileType === 'excel' && selectedSheetName === '',
        columns: fileType === 'excel' && documentType === 'RCM' && selectedColumns.length === 0,
        header: fileType === 'excel' && selectedHeader === '', 
    };

    setErrors(newErrors);
    
    if (Object.values(newErrors).some((error) => error) || fileSizeError) {
        return;
    }

    const formattedDate = date
        ? `${String(date.getDate()).padStart(2, '0')}-${String(date.getMonth() + 1).padStart(2, '0')}-${date.getFullYear()}`
        : '';

    const formData = new FormData();
    formData.append('file', file);
    formData.append('subject', subject);

    if (fileType === 'pdf' || fileType === 'word') {
        formData.append('date', formattedDate);
        formData.append('regulator', selectedRegulator);
    } else if (fileType === 'excel') {
      const fileInfo = {
        sheet_name: selectedSheetName,
        column_list: documentType === 'RCM' ? selectedColumns : columns,
        header: selectedHeader,
        excel_type: documentType
    };
    formData.append('file_info', JSON.stringify(fileInfo));
    }

    onSubmit(formData);

    setSubject('');
    setDate(null);
    setFile(null);
    setSelectedRegulator('');
    setSheetnames([]);
    setSelectedSheetName('');
    setSelectedColumns([]);
    setSelectedHeader('');
    onClose();
  };


  const validateForm = () => {
    if (!fileType) return false; // no file selected

    if (fileType === 'pdf' || fileType === 'word') {
      return subject.trim() !== "" && selectedRegulator !== "";
    }

    if (fileType === "excel") {
      if (documentType === "RCM") {
        return (
          documentType !== "" &&
          subject.trim() !== "" &&
          selectedSheetName !== "" &&
          selectedHeader !== "" &&
          selectedColumns.length > 0 // must select at least one column
        );
      } else {
        return (
          documentType !== "" &&
          subject.trim() !== "" &&
          selectedSheetName !== "" &&
          selectedHeader !== ""
        );
      }
    }

    return false;
  };


  useEffect(() => {
    setIsUploadDisabled(!validateForm());
  }, [fileType, subject, selectedRegulator, documentType, selectedSheetName, selectedHeader, selectedColumns]);

  
  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="popup-modal-content">
        <h2>Upload Document</h2>
        <form className ='upload-form'onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Upload File <span className="required-asterisk">*</span>
            <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setTooltipFileVisible(true)}
                    onMouseLeave={() => setTooltipFileVisible(false)}
                    className="info-icon"
                  />
                  {tooltipFileVisible && <div className="file-tooltip">Please select a file (.pdf, .xls, .doc, docx or .xlsx)</div>}
            </label>
            <input
              ref={fileInputRef}
              type="file"
              // accept=".pdf,.xlsx, .doc, .docx"
              accept=".pdf,.xls,.xlsx,.doc,.docx"
              onChange={handleFileUpload}
              className={`input-field ${errors.file ? 'input-error' : ''}`}
              required
            />
            {/* {errors.fileType && <span className="error-text">Only PDF or Excel files are allowed.</span>} */}
            {errors.fileType && <span className="error-text">Only PDF, Word, or Excel files are allowed.</span>}
            {fileSizeError && <span className="error-text">File size should not exceed 5MB.</span>}
            {isLoading && (
              <div className="popupform-small-loader">
                <div className="popupform-loader-circle"></div>
              </div>
            )}
          </div>

          {(fileType === 'pdf' || fileType === 'word') && (
            <>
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
                  Internal Guidelines <span className="required-asterisk">*</span>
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
                  <option value="">-- Select Internal Guidelines --</option>
                  {regulators.map((regulator, index) => (
                    <option key={index} value={regulator}>{regulator}</option>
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
                  {tooltipDateVisible && <div className="date-tooltip">Enter the circular date in the format dd-mm-yyyy</div>}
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
            </>
          )}

          {fileType === 'excel' && sheetname.length > 0 && (
            <>
              {/* Document Type Dropdown */}
              <div className="form-group">
                <label>
                  Document Type <span className="required-asterisk">*</span>
                </label>
                <select
                  value={documentType}
                  onChange={(e) => setDocumentType(e.target.value)}
                  className="input-field"
                  required
                >
                  <option value="">-- Select Document Type --</option>
                  <option value="RCM">RCM</option>
                  <option value="SOP">SOP</option>
                </select>
              </div>

              {/* Subject Field */}
              <div className="form-group">
                <label>
                  Subject <span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setTooltipVisible(true)}
                    onMouseLeave={() => setTooltipVisible(false)}
                    className="info-icon"
                  />
                  {tooltipVisible && (
                    <div className="tooltip">
                      Unique subject name for retrieving the document later
                    </div>
                  )}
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

              {/* Select Sheet Name */}
              <div className="form-group">
                <label>
                  Select Sheet Name <span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setSheetnameTooltipVisible(true)}
                    onMouseLeave={() => setSheetnameTooltipVisible(false)}
                    className="info-icon"
                  />
                  {sheetnametooltipVisible && (
                    <div className="sheetName-tooltip">
                      Please select the row number that contains the column headers
                    </div>
                  )}
                </label>
                <select
                  value={selectedSheetName}
                  onChange={(e) => {
                    const selectedOption = { value: e.target.value };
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
              </div>

              {/* Header Row Number */}
              <div className="form-group">
                <label>
                  Header Row Number <span className="required-asterisk">*</span>
                  <FontAwesomeIcon
                    icon={faInfoCircle}
                    onMouseEnter={() => setHeaderTooltipVisible(true)}
                    onMouseLeave={() => setHeaderTooltipVisible(false)}
                    className="info-icon"
                  />
                  {headertooltipVisible && (
                    <div className="header-row-tooltip">
                      Please select the row number that contains the column headers
                    </div>
                  )}
                </label>
                <div className="header-row-container">
                <select
                  value={selectedHeader}
                  onChange={handleHeaderChange}
                  className="input-field"
                  required
                >
                  <option value="">-- Select Header --</option>
                  {[...Array(10).keys()].map((num) => (
                    <option key={num + 1} value={num + 1}>
                      {num + 1}
                    </option>
                  ))}
                </select>
                {isLoading && (
                <div className="popupform-small-loader">
                  <div className="popupform-loader-circle"></div>
                </div>
              )}
              </div>
              </div>
            </>
          )}


          {/* Show 'Select Control Column' only if documentType is 'RCM' */}
          {documentType === 'RCM' && selectedSheetName && columns.length > 0 && (
            <div className="form-group">
              <label>
                Select Control Column <span className="required-asterisk">*</span>
                <FontAwesomeIcon
                  icon={faInfoCircle}
                  onMouseEnter={() => setColumnTooltipVisible(true)}
                  onMouseLeave={() => setColumnTooltipVisible(false)}
                  className="info-icon"
                />
                {columntooltipVisible && (
                  <div className="columName-tooltip">
                    Please select the row number that contains the column headers
                  </div>
                )}
              </label>
              <div className="select-columns-container">
                <MultiSelectDropdown
                  optionsList={columns}
                  placeholder="-- Select Columns --"
                  onSelectionChange={(selectedOptions) => handleColumnChange(selectedOptions)}
                  selectedOptions={selectedColumns}
                />
              </div>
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