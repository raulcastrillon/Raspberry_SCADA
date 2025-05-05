import React from '@ui/microreact';

export default function Loading() {
  return (
    <div className="loading">
      <svg
        className="loading-spinner"
        viewBox="0 0 50 50"
        xmlns="http://www.w3.org/2000/svg"
      >
        <circle
          className="loading-path"
          cx="25"
          cy="25"
          r="20"
          fill="none"
          strokeWidth="5"
        />
      </svg>
    </div>
  );
}
