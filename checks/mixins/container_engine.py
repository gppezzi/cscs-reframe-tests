# Copyright Swiss National Supercomputing Centre (CSCS/ETH Zurich)
# ReFrame Project Developers. See the top-level LICENSE file for details.
#
# SPDX-License-Identifier: BSD-3-Clause

import os

import reframe as rfm
import reframe.utility.typecheck as typ

from reframe.core.exceptions import EnvironError


class ContainerEngineMixin(rfm.RegressionTestPlugin):
    #: Slurm option to activate the SPANK plugin for container integration.
    #:
    #: :default: ``environment``
    spank_option = variable(str, value='environment')

    #: The container image to use.
    #:
    #: :default: ``required``
    container_image = variable(str)

    #: The working directory of the container.
    #:
    #: Setting to `None` will not set any workdir for the container
    #:
    #: :default: ``'/rfm_workdir/'``
    container_workdir = variable(str, type(None), value='/rfm_workdir')

    #: A list of the container mounts following the <src dir>:<target dir>
    #: convention.
    #: The test stage directory is always mounted on `/rfm_workdir`.
    #:
    #: :default: ``[]``
    container_mounts = variable(typ.List[str], value=[])

    #: A dictionary of key/values to pass to the container environment.
    #: Useful for setting arbitrary parameters in the EDF.
    #:
    #: :default: ``{}``
    container_env_key_values = variable(typ.Dict[str, object], value={})

    #: A dictionary of tables to pass to the container environment.
    #: For each key, a dictionary of key/value pairs is given.
    #:
    #: :default: ``{}``
    container_env_table = variable(typ.Dict[str, typ.Dict[str, str]], value={})

    @run_before('run')
    def create_env_file(self):
        # Under a remote scheduler (FirecREST), rebase the stage-dir mount
        # source to the remote stage directory.
        remote_stagedir = remote_stage_path(self.stagedir)
        mounts = ',\n'.join(f'"{m}"' for m in self.container_mounts)
        toml_lines = [
            f'image = "{self.container_image}"',
            f'mounts = [',
            f'"{remote_stagedir}:/rfm_workdir",',
            mounts,
            f']',
        ]
        if self.container_workdir:
            toml_lines += [f'workdir = "{self.container_workdir}"']

        for k, v in self.container_env_key_values.items():
            toml_lines.append(f'{k} = {v}')

        for table_name, values in self.container_env_table.items():
            if values:
                toml_lines.append(f'[{table_name}]')
                for k, v in values.items():
                    toml_lines.append(f'{k} = "{v}"')

        self.env_file = f'{self.stagedir}/rfm_env.toml'
        with open(self.env_file, 'w') as f:
            f.write('\n'.join(ln for ln in toml_lines if ln))

    @run_before('run')
    def set_container_engine_env_launcher_options(self):
        # Under a remote scheduler (FirecREST), the job script executes on the
        # remote system: rebase the EDF path to the remote stage directory.
        remote_env_file = remote_stage_path(self.env_file)
        self.job.launcher.options += [
            f'--{self.spank_option}={remote_env_file}'
        ]


def f7t_remote_stage():
    """True when reframe runs off-system under the firecrest-slurm scheduler."""
    return os.environ.get('CSCS_RFM_FIRECREST_REMOTE_STAGE') == '1'


def remote_stage_path(local_path):
    """Rebase a local stage path to the remote (FirecREST) stage path.

    Under the firecrest-slurm scheduler the job script executes on the
    remote system, so any stagedir-derived path embedded in the job
    script or EDF must point at the remote stage directory.  This is a
    no-op unless the scheduler signalled CSCS_RFM_FIRECREST_REMOTE_STAGE.
    """
    if not f7t_remote_stage():
        return local_path
    import reframe.core.runtime as rt
    return os.path.join(
        os.environ['FIRECREST_BASEDIR'],
        os.path.relpath(local_path, rt.runtime().stage_prefix)
    )


class ContainerEngineCPEMixin(rfm.RegressionTestPlugin):
    @run_after('setup')
    def set_container_mounts(self):
        current_environ = self.current_environ
        self.build_locally = False
        if 'cpe_ce_image' in current_environ.resources:
            if os.environ.get('CSCS_RFM_CPE_CE', None) is not None:
                self.extra_resources = {
                    'cpe_ce_mount': {
                        'stagedir': self.stagedir
                    }
                }
            else:
                raise EnvironError(
                    "enviroment variable 'CSCS_RFM_CPE_CE' is undefined")
