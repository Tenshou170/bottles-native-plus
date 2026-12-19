import os
import shlex
from typing import Optional

from bottles.backend.logger import Logger
from bottles.backend.utils.manager import ManagerUtils
from bottles.backend.wine.winepath import WinePath
from bottles.backend.wine.wineprogram import WineProgram

logging = Logger()


class Start(WineProgram):
    program = "Wine Starter"
    command = "start"

    def run(
        self,
        file: str,
        terminal: bool = True,
        args: str = "",
        environment: Optional[dict] = None,
        pre_script: Optional[str] = None,
        post_script: Optional[str] = None,
        pre_script_args: Optional[str] = None,
        post_script_args: Optional[str] = None,
        cwd: Optional[str] = None,
        background: bool = False,
        sandbox_override: Optional[str] = None,
        host_cwd: bool = False,
    ):
        winepath = WinePath(self.config)
        if self.config.Parameters.use_umu and ManagerUtils.is_proton_bottle(
            self.config
        ):
            direct_file = file
            if (
                len(direct_file) >= 2
                and direct_file[0] == direct_file[-1]
                and direct_file[0] in ("'", '"')
            ):
                direct_file = direct_file[1:-1]

            if winepath.is_unix(direct_file):
                direct_file = shlex.quote(direct_file)
            else:
                direct_file = winepath.to_unix(
                    direct_file,
                    native=True,
                    sandbox_override=sandbox_override,
                )
                direct_file = os.path.realpath(direct_file)
                direct_file = shlex.quote(direct_file)
            if args:
                direct_file = f"{direct_file} {args}"
            self.command = ""
            return self.launch(
                args=direct_file,
                communicate=True,
                terminal=terminal,
                environment=environment,
                pre_script=pre_script,
                post_script=post_script,
                pre_script_args=pre_script_args,
                post_script_args=post_script_args,
                cwd=cwd,
                minimal=False,
                action_name="run",
                sandbox_override=sandbox_override,
                use_umu=None,
            )
        start_options = "/b " if background else ""
        working_dir = cwd
        is_unix_file = winepath.is_unix(file)
        if (
            not (host_cwd and is_unix_file)
            and working_dir not in [None, ""]
            and winepath.is_unix(working_dir)
        ):
            working_dir = winepath.to_windows(
                working_dir,
                sandbox_override=sandbox_override,
            )
        directory_option = (
            f"/d {shlex.quote(working_dir)} "
            if working_dir and not (host_cwd and is_unix_file)
            else ""
        )

        if is_unix_file:
            _args = f"{start_options}/wait {directory_option}/unix {file}"
        else:
            _args = f"{start_options}/wait {directory_option}{file}"

        return self.launch(
            args=(_args, args),
            communicate=True,
            terminal=terminal,
            environment=environment,
            pre_script=pre_script,
            post_script=post_script,
            pre_script_args=pre_script_args,
            post_script_args=post_script_args,
            cwd=cwd,
            minimal=False,
            action_name="run",
            sandbox_override=sandbox_override,
            use_umu=None,
        )
