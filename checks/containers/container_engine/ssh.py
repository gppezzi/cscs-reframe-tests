# Copyright Swiss National Supercomputing Centre (CSCS/ETH Zurich)
# ReFrame Project Developers. See the top-level LICENSE file for details.
#
# SPDX-License-Identifier: BSD-3-Clause

import pathlib
import sys
import os

import reframe as rfm
import reframe.utility.sanity as sn

sys.path.append(str(pathlib.Path(__file__).parent.parent.parent / 'mixins'))

from container_engine import ContainerEngineMixin  # noqa: E402


@rfm.simple_test
class SSH_CE(rfm.RunOnlyRegressionTest, ContainerEngineMixin):
    descr = 'Checks if SSH is available with CE'
    valid_prog_environs = ['builtin']
    valid_systems = ['+ce']
    maintainers = ['amadonna', 'UE']
    test_name = 'ssh'
    num_nodes = variable(int, value=1)
    container_image = 'ubuntu:24.04'
    container_env_table = {
        'annotations.com.hooks': {
            'ssh.enabled': 'true',
        }
    }
    tags = {'production', 'ce', 'maintenance'}

    # UID owning the hook-started daemon inside the container. Defaults
    # to the client uid (reframe running on the target system); override
    # with -S <Check>.job_uid=<remote uid> when reframe runs off-system
    # (e.g. via the firecrest-slurm scheduler).
    job_uid = variable(int, value=os.getuid())
    executable = 'pgrep'

    @run_before('run')
    def set_pgrep_opts(self):
        self.executable_opts = ['--list-full', '--uid', f'{self.job_uid}', '--full',
                       '"^/opt/oci-hooks/ssh/dropbear/bin/dropbear.*-p 15263.*$"']

    @sanity_function
    def assert_sanity(self):
        return sn.assert_found(r'^\d+ /opt/oci-hooks/ssh/dropbear/bin/dropbear.*-p 15263.*$', self.stdout)
