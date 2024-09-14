import React, { useState } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faTimes, faInfoCircle } from '@fortawesome/free-solid-svg-icons'; 
import './PopupForm.css';

const PopupForm = ({ isOpen, onClose, onSubmit }) => {
  const [subject, setSubject] = useState('');
  const [date, setDate] = useState('');
  const [file, setFile] = useState(null);
  const [tooltipVisible, setTooltipVisible] = useState(false);
  const [errors, setErrors] = useState({ subject: false, date: false, file: false });

  const handleFileChange = (event) => {
    setFile(event.target.files[0]);
  };

  const handleSubmit = (event) => {
    event.preventDefault();

    const newErrors = {
      subject: subject.trim() === '',
      date: date.trim() === '',
      file: file === null,
    };

    setErrors(newErrors);
    if (newErrors.subject || newErrors.date || newErrors.file) {
      return;
    }

    const formData = new FormData();
    formData.append('subject', subject); 
    formData.append('date', date);     
    formData.append('files', file);     

    onSubmit(formData);
    setSubject('');
    setDate('');
    setFile(null);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="popup-modal-content">
        <h2>Upload File</h2>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="subject-label">
              Subject
              <FontAwesomeIcon 
                icon={faInfoCircle} 
                className="info-icon" 
                onMouseEnter={() => setTooltipVisible(true)}
                onMouseLeave={() => setTooltipVisible(false)}
              />
              {tooltipVisible && (
                <div className="tooltip">Unique subject name that can be used to retrieve the same document later</div>
              )}
            </label>
            <input
              type="text"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              required
              className={`input-field ${errors.subject ? 'input-error' : ''}`}
            />
            {errors.subject && <span className="error-text">Subject is required.</span>}
          </div>
          <div className="form-group">
            <label className='date'>Date</label>
            <input
              type="text"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              pattern="\d{2}-\d{2}-\d{4}"
              placeholder="dd-mm-yyyy"
              required
              className={`input-field ${errors.date ? 'input-error' : ''}`}
            />
            {errors.date && <span className="error-text">Date is required.</span>}
          </div>
          <div className="form-group">
            <label className='upload-file'>Upload File</label>
            <input
              type="file"
              onChange={handleFileChange}
              required
              className={`input-field ${errors.file ? 'input-error' : ''}`}
            />
            {errors.file && <span className="error-text">File is required.</span>}
          </div>
          <button type="submit" className="popup-submit-button">
            Submit
          </button>
        </form>
        <FontAwesomeIcon 
          icon={faTimes} 
          className="close-icon" 
          onClick={onClose} 
        />
      </div>
    </div>
  );
};

export default PopupForm;
