import { Panel } from './Panel';

const steps = [
  ['Import your project', 'Paste a public GitHub URL or upload a ZIP of the project root. Include the dependency manifest and lockfile. Leave out secrets, installed packages and build folders.'],
  ['Check the detected stack', 'Confirm the framework, startup command and application port. You can edit the command and port before generating files.'],
  ['Review the Docker files', 'Preview your Dockerfile, .dockerignore and optional Compose file. Download them together as a ZIP or copy individual files.'],
  ['Run a security audit', 'Review the findings and suggested changes. DockerMind checks files without building or running an image.'],
];

export function GuideModal({ isOpen, onClose }: {isOpen: boolean; onClose: () => void}) {
  if (!isOpen) return null;
  return (
    <Panel title="Project guide" onClose={onClose}>
      <ol className="space-y-5">
        {steps.map(([label, text], i) => (
          <li key={label} className="flex gap-3">
            <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-red-50 text-sm font-bold text-[#bd151d]">{i+1}</span>
            <div><h3 className="font-semibold">{label}</h3><p className="mt-1 text-sm leading-relaxed text-neutral-600">{text}</p></div>
          </li>
        ))}
      </ol>
    </Panel>
  );
}
