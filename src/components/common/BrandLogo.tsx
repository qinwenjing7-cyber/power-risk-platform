import { useId } from 'react';

interface Props {
  size?: number;
}

export default function BrandLogo({ size = 20 }: Props) {
  const gradId = useId();
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      style={{
        display: 'block',
        filter: 'drop-shadow(0 0 6px rgba(240, 165, 0, 0.5))',
      }}
    >
      <defs>
        <linearGradient id={gradId} x1="12" y1="2" x2="12" y2="22" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#ffe082" />
          <stop offset="48%" stopColor="#f0a500" />
          <stop offset="100%" stopColor="#d97706" />
        </linearGradient>
      </defs>
      <path
        d="M13.6 2L5.5 13.2h5.7L9.8 22l8.7-11.6h-5.8L13.6 2z"
        fill={`url(#${gradId})`}
        stroke="#fde68a"
        strokeWidth="0.6"
        strokeLinejoin="miter"
      />
      <path
        d="M13 4.2L7.3 12.1h4.6"
        stroke="rgba(255, 255, 255, 0.45)"
        strokeWidth="0.8"
        strokeLinecap="square"
        strokeLinejoin="miter"
      />
    </svg>
  );
}
