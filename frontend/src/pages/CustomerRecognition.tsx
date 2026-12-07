import React from 'react';

const CustomerRecognition: React.FC = () => (
  <div className="p-4 lg:p-8 max-w-7xl mx-auto">
    <div className="p-6 rounded-2xl glass-panel">
      <h2 className="text-xl font-bold text-[var(--text-primary)]">Customer biometrics are disabled</h2>
      <p className="mt-2 text-sm text-[var(--text-secondary)]">
        Voluntary loyalty check-ins use validated customer codes and require an authorized operator API request.
      </p>
    </div>
  </div>
);

export default CustomerRecognition;
