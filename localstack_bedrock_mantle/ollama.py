"""Ollama container utilities."""

import logging
import os

import requests

from localstack import config
from localstack.utils.container.container import TCPProxiedContainer
from localstack.utils.container_utils.container_client import BindMount, VolumeMappings
from localstack.utils.docker_utils import get_host_path_for_path_in_docker
from localstack.utils.net import get_free_tcp_port
from localstack.utils.strings import short_uid

LOG = logging.getLogger(__name__)


class OllamaServer(TCPProxiedContainer):
    def __init__(self):

        host_path = os.path.join(
            get_host_path_for_path_in_docker(config.dirs.cache),
            "localstack-extension-bedrock-mantle/ollama",
        )

        super().__init__(
            container_port=11434,
            port=get_free_tcp_port(),
            image="ollama/ollama",
            container_name=f"localstack-bedrock-ollama-{short_uid()}",
            volumes=VolumeMappings(
                [
                    BindMount(
                        os.path.join(host_path, "root/.ollama"),
                        "/root/.ollama",
                    ),
                    BindMount(
                        os.path.join(host_path, "home/ubuntu/.ollama"),
                        "/home/ubuntu/.ollama",
                    ),
                ]
            ),
        )

    @property
    def api_url(self):
        return self.url + "/api"

    def pull_model(self, model_id: str):
        """
        Uses the ollama API to pull a model.

        :param model_id: the model to pull
        """
        response = requests.post(
            url=f"{self.api_url}/pull",
            json={"model": model_id, "stream": True},
        )
        response.raise_for_status()
        try:
            for line in response.iter_lines():
                if line:
                    decoded = line.decode()
                    LOG.debug("Pulling model %s: %s", model_id, decoded)
        finally:
            response.close()

        LOG.debug("Pulled model %s", model_id)
