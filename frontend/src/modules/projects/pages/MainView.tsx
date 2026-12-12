import { Link } from "react-router"

import { PageHeader } from "@/components/ui/PageHeader"
import { paths } from "@/routes/paths"

import { ProjectsCard } from "../components/ProjectsCard"

const sampleProjects = [
  { id: 1, name: "Proyecto Alpha" },
  { id: 2, name: "Proyecto Beta" },
]

export function Component() {
  return (
    <>
      <PageHeader title="Proyectos" description="Listado de proyectos" />
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {sampleProjects.map((project) => (
          <li key={project.id}>
            <Link to={paths.dashboard.projects.id(project.id)}>
              <ProjectsCard title={project.name}>
                <p className="mt-2 text-sm text-slate-500">Ver detalle</p>
              </ProjectsCard>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
