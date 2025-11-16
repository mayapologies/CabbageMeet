import React, { useMemo, useState } from 'react';
import WeeklyCalendar from './components/WeeklyCalendar/WeeklyCalendar';
import DayCalendar from './components/WeeklyCalendar/DayCalendar';
import MonthCalendar from './components/WeeklyCalendar/MonthCalendar';
import YearCalendar from './components/WeeklyCalendar/YearCalendar';
import MiniMonthPicker from './components/WeeklyCalendar/MiniMonthPicker';
import TaskSidebar from './components/SidebarTasks/TaskSidebar';
import TaskPopover from './components/TaskPopover/TaskPopover';
import { HOURS_START, minutesToTimeString, timeToMinutes } from './components/WeeklyCalendar/timeUtils';
import './index.css';
import './App.css';

const WEEKDAY_ORDER = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const DAY_KEY_BY_JS_INDEX = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const VIEW_BUTTONS = [
  { id: 'day', label: 'Day' },
  { id: 'week', label: 'Week' },
  { id: 'month', label: 'Month' },
  { id: 'year', label: 'Year' },
];
const JS_DAY_TO_KEY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const GROUP_COLORS = ['#4CAF50', '#F2B705', '#29B6F6', '#AB47BC', '#FF7043', '#8D6E63', '#00ACC1'];
const DEFAULT_GROUPS = [
  { id: 'grp-work', name: 'Work', color: '#4CAF50' },
  { id: 'grp-study', name: 'Homework', color: '#F2B705' },
  { id: 'grp-gym', name: 'Gym', color: '#29B6F6' },
];

const sampleSchedule = [
  { course: "CS 137", type: "LEC", day: "Mon", start: "10:00", end: "11:20", color: "#4CAF50" },
  { course: "MATH 135", type: "TUT", day: "Wed", start: "14:30", end: "15:20", color: "#29B6F6" },
  { course: "CS 137", type: "LAB", day: "Thu", start: "09:00", end: "10:20", color: "#AB47BC" },
  { course: "ENGL 109", type: "LEC", day: "Tue", start: "13:00", end: "14:20", color: "#FF7043" },
];

const getWeekStart = (baseDate) => {
  const date = new Date(baseDate);
  const diff = (date.getDay() + 6) % 7;
  date.setDate(date.getDate() - diff);
  date.setHours(0, 0, 0, 0);
  return date;
};

const shiftMonthDate = (date, direction) => {
  const next = new Date(date);
  const day = date.getDate();
  next.setDate(1);
  next.setMonth(date.getMonth() + direction);
  const maxDay = new Date(next.getFullYear(), next.getMonth() + 1, 0).getDate();
  next.setDate(Math.min(day, maxDay));
  return next;
};

const buildWeekDays = (currentDate) => {
  const start = getWeekStart(currentDate);
  return WEEKDAY_ORDER.map((key, idx) => {
    const dayDate = new Date(start);
    dayDate.setDate(start.getDate() + idx);
    return {
      key,
      label: dayDate.toLocaleDateString('en-US', { weekday: 'short' }),
      dateLabel: dayDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
      fullDate: dayDate,
    };
  });
};

const formatWeekRange = (weekDays) => {
  if (!weekDays.length) return '';
  const first = weekDays[0].fullDate;
  const last = weekDays[weekDays.length - 1].fullDate;
  const formatter = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' });
  return `${formatter.format(first)} – ${formatter.format(last)}`;
};

const createId = (prefix) => `${prefix}-${Math.random().toString(36).slice(2, 8)}`;
const formatDayLabel = (date) =>
  date.toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' });
const toTimeString = (date) =>
  `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
const buildStartDate = (dateISO, timeString) => {
  const base = new Date(dateISO);
  const minutes = timeToMinutes(timeString);
  if (!Number.isFinite(minutes)) return base;
  base.setHours(0, 0, 0, 0);
  base.setMinutes(minutes);
  return base;
};

function App() {
  const [view, setView] = useState('week');
  const [currentDate, setCurrentDate] = useState(() => new Date());
  const [taskGroups, setTaskGroups] = useState(DEFAULT_GROUPS);
  const [tasks, setTasks] = useState([]);
  const [popover, setPopover] = useState({ open: false, position: { x: 0, y: 0 }, data: null });
  const [showImportDialog, setShowImportDialog] = useState(false);
  const [scheduleInput, setScheduleInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [importMethod, setImportMethod] = useState('quest');

  const weekDays = useMemo(() => buildWeekDays(currentDate), [currentDate]);
  const weekSubtitle = useMemo(() => formatWeekRange(weekDays), [weekDays]);
  const daySubtitle = useMemo(
    () => currentDate.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' }),
    [currentDate]
  );
  const monthSubtitle = useMemo(
    () => currentDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' }),
    [currentDate]
  );
  const yearSubtitle = useMemo(
    () => currentDate.getFullYear().toString(),
    [currentDate]
  );

  const viewSubtitle = useMemo(() => {
    switch (view) {
      case 'day':
        return daySubtitle;
      case 'week':
        return weekSubtitle;
      case 'month':
        return monthSubtitle;
      case 'year':
        return yearSubtitle;
      default:
        return '';
    }
  }, [view, daySubtitle, weekSubtitle, monthSubtitle, yearSubtitle]);

  const currentDayKey = DAY_KEY_BY_JS_INDEX[currentDate.getDay()];
  const defaultGroupId = taskGroups[0]?.id ?? null;

  const calendarEvents = useMemo(() => {
    return tasks.map((task) => {
      const start = new Date(task.startISO);
      const end = new Date(start.getTime() + task.duration * 60000);
      const group = taskGroups.find((g) => g.id === task.groupId);
      return {
        course: task.title,
        type: group?.name ?? 'Task',
        day: JS_DAY_TO_KEY[start.getDay()],
        start: toTimeString(start),
        end: toTimeString(end),
        color: group?.color ?? '#CBD5F5',
        metadata: { taskId: task.id },
      };
    });
  }, [tasks, taskGroups]);

  const emptyForm = useMemo(() => {
    const startOfDay = new Date(currentDate);
    startOfDay.setHours(0, 0, 0, 0);
    return {
      id: null,
      title: '',
      groupId: defaultGroupId ?? '',
      dateISO: startOfDay.toISOString(),
      dayLabel: formatDayLabel(startOfDay),
      startTime: minutesToTimeString(HOURS_START * 60),
      duration: 60,
    };
  }, [currentDate, defaultGroupId]);

  const openTaskPopover = (data, anchor) => {
    if (!data || !defaultGroupId) return;
    const baseDate = data.dateISO ? new Date(data.dateISO) : new Date(currentDate);
    baseDate.setHours(0, 0, 0, 0);
    setPopover({
      open: true,
      position: anchor ?? { x: window.innerWidth / 2, y: window.innerHeight / 2 },
      data: {
        id: data.id ?? null,
        title: data.title ?? '',
        groupId: data.groupId ?? defaultGroupId,
        dateISO: baseDate.toISOString(),
        dayLabel: data.dayLabel ?? formatDayLabel(baseDate),
        startTime: data.startTime ?? minutesToTimeString(HOURS_START * 60),
        duration: data.duration ?? 60,
      },
    });
  };

  const closePopover = () => setPopover({ open: false, position: { x: 0, y: 0 }, data: null });

  const handleSlotSelect = ({ dayDate, minutesFromStart, clientX, clientY }) => {
    if (!dayDate || !defaultGroupId) return;
    const iso = new Date(dayDate);
    iso.setHours(0, 0, 0, 0);
    const dayLabel = formatDayLabel(iso);
    const startTime = minutesToTimeString(minutesFromStart ?? HOURS_START * 60);
    openTaskPopover(
      { dateISO: iso.toISOString(), dayLabel, startTime, title: '', groupId: defaultGroupId },
      { x: clientX, y: clientY }
    );
  };

  const handleEventSelect = (metadata, event) => {
    if (!metadata?.taskId) return;
    const task = tasks.find((t) => t.id === metadata.taskId);
    if (!task) return;
    const start = new Date(task.startISO);
    const dayDate = new Date(start);
    dayDate.setHours(0, 0, 0, 0);
    const anchor = event
      ? { x: event.clientX, y: event.clientY }
      : { x: window.innerWidth / 2, y: window.innerHeight / 2 };
    openTaskPopover(
      {
        id: task.id,
        title: task.title,
        groupId: task.groupId,
        dateISO: dayDate.toISOString(),
        dayLabel: formatDayLabel(start),
        startTime: toTimeString(start),
        duration: task.duration,
      },
      anchor
    );
  };

  const handleSaveTask = (form) => {
    if (!form.title.trim() || !form.groupId) return;
    const startDate = buildStartDate(form.dateISO, form.startTime);
    const payload = {
      id: form.id ?? createId('task'),
      title: form.title.trim(),
      groupId: form.groupId,
      startISO: startDate.toISOString(),
      duration: Number(form.duration) || 60,
    };
    setTasks((prev) => {
      const exists = prev.some((task) => task.id === payload.id);
      return exists ? prev.map((task) => (task.id === payload.id ? payload : task)) : [...prev, payload];
    });
    closePopover();
  };

  const handleDeleteTask = (taskId) => {
    setTasks((prev) => prev.filter((task) => task.id !== taskId));
    closePopover();
  };

  const handleAddGroup = (label) => {
    const trimmed = label.trim();
    if (!trimmed) return;
    const color = GROUP_COLORS[taskGroups.length % GROUP_COLORS.length];
    setTaskGroups((prev) => [...prev, { id: createId('grp'), name: trimmed, color }]);
  };

  const handleDeleteGroup = (groupId) => {
    if (taskGroups.length <= 1) return;
    const filtered = taskGroups.filter((group) => group.id !== groupId);
    const fallbackId = filtered[0]?.id ?? null;
    setTaskGroups(filtered);
    if (fallbackId) {
      setTasks((prev) => prev.map((task) => (task.groupId === groupId ? { ...task, groupId: fallbackId } : task)));
    } else {
      setTasks([]);
    }
  };

  const shiftDate = (direction) => {
    setCurrentDate((prev) => {
      let next = new Date(prev);
      switch (view) {
        case 'day':
          next.setDate(prev.getDate() + direction);
          break;
        case 'week':
          next.setDate(prev.getDate() + direction * 7);
          break;
        case 'month':
          next = shiftMonthDate(prev, direction);
          break;
        case 'year':
          next.setFullYear(prev.getFullYear() + direction);
          break;
        default:
          next.setDate(prev.getDate() + direction);
      }
      return next;
    });
  };

  const handleToday = () => {
    setCurrentDate(new Date());
  };
  const handleMiniMonthNavigate = (direction) => {
    setCurrentDate((prev) => shiftMonthDate(prev, direction));
  };
  const handleMiniSelect = (date) => {
    setCurrentDate(new Date(date.getFullYear(), date.getMonth(), date.getDate()));
  };

  const renderCalendar = () => {
    switch (view) {
      case 'day':
        return (
          <DayCalendar
            events={calendarEvents}
            dayKey={currentDayKey}
            dayLabel={daySubtitle}
            dayDate={currentDate}
            onSlotSelect={handleSlotSelect}
            onEventSelect={handleEventSelect}
          />
        );
      case 'week':
        return (
          <WeeklyCalendar
            events={calendarEvents}
            weekDays={weekDays}
            onSlotSelect={handleSlotSelect}
            onEventSelect={handleEventSelect}
          />
        );
      case 'month':
        return <MonthCalendar currentDate={currentDate} events={calendarEvents} />;
      case 'year':
        return <YearCalendar currentDate={currentDate} />;
      default:
        return null;
    }
  };

  const handleUpdateGroupColor = (groupId, color) => {
    setTaskGroups((prev) =>
      prev.map((group) => (group.id === groupId ? { ...group, color } : group))
    );
  };

  const handleImportClick = () => setShowImportDialog(true);
  const handleCloseImportDialog = () => {
    setShowImportDialog(false);
    setScheduleInput('');
    setImportMethod('quest');
  };

  const importSchedule = async (url, body, errorMsg) => {
    setIsLoading(true);
    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await response.json();
      if (data.success) {
        alert(`Schedule imported successfully! Found ${data.coursesCount} courses.`);
        handleCloseImportDialog();
      } else {
        alert(`Error: ${data.error}\n${data.details || ''}`);
      }
    } catch (error) {
      console.error('Error importing schedule:', error);
      alert(errorMsg);
    } finally {
      setIsLoading(false);
    }
  };

  const handleIcalFileChange = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    const fileContent = await file.text();
    await importSchedule(
      'http://localhost:5000/api/schedules/icalendar',
      { icalContent: fileContent },
      'Failed to import iCalendar file. Please check that the backend is running and try again.'
    );
    event.target.value = '';
  };

  const handleQuestSubmit = async () => {
    await importSchedule(
      'http://localhost:5000/api/schedules',
      { scheduleText: scheduleInput },
      'Failed to import schedule. Please check that the backend is running and try again.'
    );
  };

  return (
    <div className="cm-page">
      <header className="cm-toolbar">
      <div>
          <h1>CabbageMeet — Calendar</h1>
          <p className="cm-toolbar-subtitle">{viewSubtitle}</p>
        </div>
        <div className="cm-toolbar-actions">
          <button className="cm-btn" onClick={handleToday}>Today</button>
          <div className="cm-nav-group">
            <button className="cm-btn icon" onClick={() => shiftDate(-1)}>‹</button>
            <button className="cm-btn icon" onClick={() => shiftDate(1)}>›</button>
      </div>
          <div className="cm-view-toggle">
            {VIEW_BUTTONS.map((option) => (
              <button
                key={option.id}
                className={`cm-btn toggle ${view === option.id ? 'active' : ''}`}
                onClick={() => setView(option.id)}
              >
                {option.label}
        </button>
            ))}
          </div>
          <button className="cm-btn primary" type="button" onClick={handleImportClick}>
            Import Schedule
          </button>
        </div>
      </header>

      <main className="cm-calendar-area">
        <div className="cm-layout">
          <aside className="cm-sidebar">
            <MiniMonthPicker
              currentDate={currentDate}
              onNavigateMonth={handleMiniMonthNavigate}
              onSelectDate={handleMiniSelect}
            />
            <TaskSidebar
              groups={taskGroups}
              tasks={tasks}
              onAddGroup={handleAddGroup}
              onDeleteGroup={handleDeleteGroup}
              onUpdateGroupColor={handleUpdateGroupColor}
            />
          </aside>
          <section className="cm-main-panel">
            {renderCalendar()}
          </section>
        </div>
      </main>
      <TaskPopover
        open={popover.open}
        position={popover.position}
        groups={taskGroups}
        initialData={popover.data ?? emptyForm}
        onSave={handleSaveTask}
        onDelete={handleDeleteTask}
        onClose={closePopover}
      />
      {showImportDialog && (
        <div className="modal-overlay" onClick={handleCloseImportDialog}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Import Schedule</h2>
              <button
                className="close-button"
                type="button"
                onClick={handleCloseImportDialog}
                aria-label="Close"
              >
                ×
              </button>
            </div>

            <div className="modal-body">
              <div className="import-method-tabs">
                <button
                  className={`method-tab ${importMethod === 'quest' ? 'active' : ''}`}
                  type="button"
                  onClick={() => setImportMethod('quest')}
                  disabled={isLoading}
                >
                  Quest Paste
                </button>
                <button
                  className={`method-tab ${importMethod === 'icalendar' ? 'active' : ''}`}
                  type="button"
                  onClick={() => setImportMethod('icalendar')}
                  disabled={isLoading}
                >
                  iCalendar File
                </button>
              </div>

              {importMethod === 'quest' ? (
                <>
                  <p className="instructions">Paste your schedule information from Quest below:</p>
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
                  <p className="instructions">Upload an iCalendar (.ics) file:</p>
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
              <button className="cancel-button" type="button" onClick={handleCloseImportDialog}>
                Cancel
              </button>
              {importMethod === 'quest' && (
                <button
                  className="submit-button"
                  type="button"
                  onClick={handleQuestSubmit}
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
  );
}

export default App;
