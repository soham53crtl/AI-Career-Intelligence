import React, { useState } from 'react'
import './App.css'

function App() {
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    
    try {
      const response = await fetch('http://localhost:8000/api/analyze-career-path', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(profile)
      })
      
      if (!response.ok) throw new Error('Failed to analyze')
      const data = await response.json()
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  if (!profile) {
    return (
      <div style={{ padding: '2rem' }}>
        <h1>Career Intelligence API</h1>
        <form onSubmit={(e) => {
          e.preventDefault()
          const formData = new FormData(e.target)
          setProfile({
            name: formData.get('name'),
            college: formData.get('college'),
            branch: formData.get('branch'),
            cgpa: parseFloat(formData.get('cgpa')),
            skills: ['Python', 'React', 'Next.js'],
            interests: ['AI', 'Startups'],
            current_year: parseInt(formData.get('year'))
          })
        }}>
          <input name="name" placeholder="Name" required />
          <input name="college" placeholder="College" defaultValue="IEM Kolkata" />
          <input name="branch" placeholder="Branch" defaultValue="CSE" />
          <input name="cgpa" type="number" step="0.1" placeholder="CGPA" defaultValue="7.5" />
          <select name="year">
            <option value="1">Year 1</option>
            <option value="2">Year 2</option>
            <option value="3">Year 3</option>
            <option value="4">Year 4</option>
          </select>
          <button type="submit">Get Career Guidance</button>
        </form>
      </div>
    )
  }

  return (
    <div style={{ padding: '2rem' }}>
      <h1>🎓 Career Intelligence</h1>
      <button onClick={() => setProfile(null)}>Back</button>
      
      {loading && <p>Loading...</p>}
      {error && <p style={{ color: 'red' }}>Error: {error}</p>}
      
      {result && (
        <div>
          <h2>Recommendation: {result.recommendation}</h2>
          <p>{result.reasoning}</p>
          <h3>Action Items:</h3>
          <ul>
            {result.action_items.map((item, i) => <li key={i}>{item}</li>)}
          </ul>
          <h3>Resources:</h3>
          <ul>
            {result.resources.map((res, i) => <li key={i}>{res}</li>)}
          </ul>
        </div>
      )}
      
      <button onClick={() => handleSubmit(new Event('submit'))}>
        {loading ? 'Analyzing...' : 'Analyze Career Path'}
      </button>
    </div>
  )
}

export default App
