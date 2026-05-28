import React, { useState, useEffect } from 'react';

/**
 * TaskDashboard Component
 * Displays real-time task status from the TaskFlow API.
 */
const TaskDashboard = () => {
  const [tasks, setTasks] = useState([]);
  
  useEffect(() => {
    fetch('/api/tasks/active')
      .then(res => res.json())
      .then(data => setTasks(data));
  }, []);

  return (
    <div className="dashboard">
      <h1>Active Tasks</h1>
      {tasks.map(task => <div key={task.id}>{task.name}</div>)}
    </div>
  );
};

export default TaskDashboard;
