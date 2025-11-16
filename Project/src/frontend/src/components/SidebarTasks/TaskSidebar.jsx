import React, { useMemo, useState } from 'react';
import './TaskSidebar.css';

const COLOR_POOL = ['#4CAF50', '#F2B705', '#29B6F6', '#AB47BC', '#FF7043', '#8D6E63', '#00ACC1'];

export default function TaskSidebar({ groups = [], tasks = [], onAddGroup, onDeleteGroup, onUpdateGroupColor }) {
	const [newGroup, setNewGroup] = useState('');

	const counts = useMemo(() => {
		const map = new Map(groups.map((g) => [g.id, 0]));
		tasks.forEach((task) => {
			if (map.has(task.groupId)) {
				map.set(task.groupId, map.get(task.groupId) + 1);
			}
		});
		return map;
	}, [groups, tasks]);

	const disableDelete = groups.length <= 1;
	const canAddGroup = newGroup.trim().length > 0;

	const handleSubmit = (e) => {
		e.preventDefault();
		const trimmed = newGroup.trim();
		if (!trimmed) return;
		onAddGroup(trimmed);
		setNewGroup('');
	};

	return (
		<div className="group-panel">
			<p className="group-panel__title">Calendars</p>
			<ul className="group-list">
				{groups.map((group, idx) => (
					<li key={group.id}>
						<div className="group-pill">
							<label className="group-color-trigger">
								<input
									type="color"
									value={group.color || COLOR_POOL[idx % COLOR_POOL.length]}
									onChange={(e) => onUpdateGroupColor?.(group.id, e.target.value)}
									className="group-color-input"
									aria-label={`Choose color for ${group.name}`}
								/>
								<span
									className="group-dot"
									style={{ backgroundColor: group.color || COLOR_POOL[idx % COLOR_POOL.length] }}
								/>
							</label>
							<span className="group-name">{group.name}</span>
						</div>
						<div className="group-actions">
							<span className="group-count">{counts.get(group.id) ?? 0}</span>
							<button
								type="button"
								className="group-delete"
								onClick={() => onDeleteGroup?.(group.id)}
								disabled={disableDelete}
								aria-label={`Delete ${group.name}`}
							>
								✕
							</button>
						</div>
					</li>
				))}
			</ul>
			<form className="group-form" onSubmit={handleSubmit}>
				<button type="submit" className="plus-pill" aria-label="Add calendar" disabled={!canAddGroup}>
					+
				</button>
				<input
					type="text"
					placeholder="Add calendar"
					value={newGroup}
					onChange={(e) => setNewGroup(e.target.value)}
				/>
			</form>
		</div>
	);
}


