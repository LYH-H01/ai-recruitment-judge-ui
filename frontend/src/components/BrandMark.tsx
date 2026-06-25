interface Props {
  size?: 'sm' | 'md' | 'lg';
}

export default function BrandMark({ size = 'md' }: Props) {
  return (
    <img
      className={`brand-mark brand-mark--${size}`}
      src="/brand-mark.svg"
      alt="AI审美官"
      draggable="false"
    />
  );
}
