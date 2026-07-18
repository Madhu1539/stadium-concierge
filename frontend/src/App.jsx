import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import ConciergePage from './pages/ConciergePage';
import CrowdDashboardPage from './pages/CrowdDashboardPage';

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <Routes>
        <Route path="/" element={<ConciergePage />} />
        <Route path="/crowd" element={<CrowdDashboardPage />} />
      </Routes>
    </BrowserRouter>
  );
}
