import React, { useState, useEffect } from 'react';

function App() {
  const [users, setUsers] = useState([]);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');

  // Fetch users from our Nginx-proxied API
  const fetchUsers = async () => {
    try {
      const response = await fetch('/api/users');
      const data = await response.json();
      setUsers(data);
    } catch (err) {
      console.error("Failed to fetch users", err);
    }
  };

  useEffect(() => { fetchUsers(); }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    // In our Nginx config, /api/ gets routed to the Backend
    const res = await fetch(`/api/users?name=${name}&email=${email}`, { method: 'POST' });
    if (res.ok) {
      setName(''); setEmail('');
      fetchUsers(); // Refresh list
    } else {
      alert("Error adding user");
    }
  };

  return (
    <div style={{ padding: '20px' }}>
      <h1>User Management</h1>
      <form onSubmit={handleSubmit}>
        <input placeholder="Name" value={name} onChange={e => setName(e.target.value)} />
        <input placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} />
        <button type="submit">Add User</button>
      </form>
      <ul>
        {users.map(u => <li key={u.id}>{u.name} ({u.email})</li>)}
      </ul>
    </div>
  );
}

export default App;