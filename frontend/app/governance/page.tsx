import GovernanceDashboard from '@/components/GovernanceDashboard';

export default function GovernancePage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-6">
      <div className="max-w-7xl mx-auto">
        <GovernanceDashboard />
      </div>
    </div>
  );
}
