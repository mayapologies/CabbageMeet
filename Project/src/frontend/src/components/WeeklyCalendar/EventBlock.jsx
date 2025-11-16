// EventBlock.jsx
import React from "react";

function readableTimeRange(start, end) {
	return `${start}–${end}`;
}

export default function EventBlock({ course, type, start, end, color, style, metadata, onSelect }) {
	const bg = color || "#A3C4F3";

	const handleClick = (event) => {
		event.stopPropagation();
		if (onSelect) {
			onSelect(metadata, event);
		}
	};

	return (
		<div
			className="cm-event-block"
			style={{
				...style,
				backgroundColor: bg,
			}}
			onClick={handleClick}
			title={`${course} ${type} ${readableTimeRange(start, end)}`}
		>
			<div className="cm-event-title">{course}</div>
			<div className="cm-event-sub">{type}</div>
			<div className="cm-event-time">{readableTimeRange(start, end)}</div>
		</div>
	);
}