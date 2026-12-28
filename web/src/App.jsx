import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './Layout';
import Landing from './pages/Landing';
import Overview from './pages/Overview';
import Inventory from './pages/Inventory';
import Expiry from './pages/Expiry';
import Demand from './pages/Demand';
import Suppliers from './pages/Suppliers';
import Procurement from './pages/Procurement';
import Alerts from './pages/Alerts';
import { Reports, Settings } from './pages/Misc';

// PharmaTrack web console (Phase 8) — React port of the Streamlit v6 app.
// Landing at /, console under /app/*, everything data-driven from the
// FastAPI backend (src/api.js). Unknown paths return to the landing page.
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/app" element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="inventory" element={<Inventory />} />
        <Route path="expiry" element={<Expiry />} />
        <Route path="demand" element={<Demand />} />
        <Route path="suppliers" element={<Suppliers />} />
        <Route path="procurement" element={<Procurement />} />
        <Route path="alerts" element={<Alerts />} />
        <Route path="reports" element={<Reports />} />
        <Route path="settings" element={<Settings />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
