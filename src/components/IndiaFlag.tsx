import React from 'react';

export const IndiaFlag: React.FC<{ size?: number }> = ({ size = 18 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    aria-hidden="true"
    style={{ flexShrink: 0, borderRadius: '50%', boxShadow: '0 0 0 1px rgba(0,0,0,0.08)' }}
  >
    <clipPath id="in-flag-clip">
      <circle cx="12" cy="12" r="12" />
    </clipPath>
    <g clipPath="url(#in-flag-clip)">
      <rect x="0" y="0" width="24" height="8" fill="#FF9933" />
      <rect x="0" y="8" width="24" height="8" fill="#FFFFFF" />
      <rect x="0" y="16" width="24" height="8" fill="#138808" />
      <circle cx="12" cy="12" r="2.8" fill="none" stroke="#000080" strokeWidth="0.9" />
      <circle cx="12" cy="12" r="0.7" fill="#000080" />
    </g>
  </svg>
);
