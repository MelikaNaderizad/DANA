export default function Background() {
  return (
    <div className="bg-canvas" aria-hidden="true">
      <div className="bg-halo bg-halo--top-right" />
      <div className="bg-halo bg-halo--bottom-left" />
      <div className="bg-halo bg-halo--center" />
    </div>
  );
}
