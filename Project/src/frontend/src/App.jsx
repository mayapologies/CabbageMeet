import { useState } from 'react'
import './App.css'

function App() {
  const [showImportDialog, setShowImportDialog] = useState(false)
  const [scheduleInput, setScheduleInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [importMethod, setImportMethod] = useState('quest') // 'quest' or 'icalendar'

  const handleImportClick = () => {
    setShowImportDialog(true)
  }

  const handleCloseDialog = () => {
    setShowImportDialog(false)
    setScheduleInput('')
    setImportMethod('quest')
  }

  const importSchedule = async (url, body, errorMsg) => {
    setIsLoading(true)
    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })

      const data = await response.json()

      if (data.success) {
        alert(`Schedule imported successfully! Found ${data.coursesCount} courses.`)
        handleCloseDialog()
      } else {
        alert(`Error: ${data.error}\n${data.details || ''}`)
      }
    } catch (error) {
      console.error('Error importing schedule:', error)
      alert(errorMsg)
    } finally {
      setIsLoading(false)
    }
  }

  const handleIcalFileChange = async (event) => {
    const file = event.target.files[0]
    if (!file) return

    const fileContent = await file.text()
    await importSchedule(
      'http://localhost:5000/api/schedules/icalendar',
      { icalContent: fileContent },
      'Failed to import iCalendar file. Please check that the backend is running and try again.'
    )
    event.target.value = ''
  }

  const handleSubmit = async () => {
    await importSchedule(
      'http://localhost:5000/api/schedules',
      { scheduleText: scheduleInput },
      'Failed to import schedule. Please check that the backend is running and try again.'
    )
  }

  return (
    <div className="app">
      <header className="app-header">
        <button 
          className="import-button"
          onClick={handleImportClick}
        >
          Import Schedule(s)
        </button>
        <div className="header-content">
          <h1>CabbageMeet</h1>
          <p className="subtitle">Smart Schedule Coordination</p>
        </div>
      </header>

      <main className="app-main">
      </main>

      {showImportDialog && (
        <div className="modal-overlay" onClick={handleCloseDialog}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Import Schedule</h2>
              <button 
                className="close-button"
                onClick={handleCloseDialog}
                aria-label="Close"
              >
                ×
              </button>
            </div>
            
            <div className="modal-body">
              <div className="import-method-tabs">
                <button
                  className={`method-tab ${importMethod === 'quest' ? 'active' : ''}`}
                  onClick={() => setImportMethod('quest')}
                  disabled={isLoading}
                >
                  Quest Paste
                </button>
                <button
                  className={`method-tab ${importMethod === 'icalendar' ? 'active' : ''}`}
                  onClick={() => setImportMethod('icalendar')}
                  disabled={isLoading}
                >
                  iCalendar File
                </button>
              </div>

              {importMethod === 'quest' ? (
                <>
                  <p className="instructions">
                    Paste your schedule information from Quest below:
                  </p>
                  <textarea
                    className="schedule-input"
                    value={scheduleInput}
                    onChange={(e) => setScheduleInput(e.target.value)}
                    placeholder="Paste your schedule here..."
                    rows={10}
                    disabled={isLoading}
                  />
                </>
              ) : (
                <>
                  <p className="instructions">
                    Upload an iCalendar (.ics) file:
                  </p>
                  <div className="file-upload-area">
                    <input
                      type="file"
                      id="ical-file-input"
                      accept=".ics"
                      onChange={handleIcalFileChange}
                      disabled={isLoading}
                      style={{ display: 'none' }}
                    />
                    <label htmlFor="ical-file-input" className="file-upload-button">
                      {isLoading ? 'Importing...' : 'Choose iCalendar File'}
                    </label>
                    <p className="file-hint">Select a .ics file from your calendar application</p>
                  </div>
                </>
              )}
            </div>

            <div className="modal-footer">
              <button 
                className="cancel-button"
                onClick={handleCloseDialog}
              >
                Cancel
              </button>
              {importMethod === 'quest' && (
                <button 
                  className="submit-button"
                  onClick={handleSubmit}
                  disabled={!scheduleInput.trim() || isLoading}
                >
                  {isLoading ? 'Importing...' : 'Import'}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
