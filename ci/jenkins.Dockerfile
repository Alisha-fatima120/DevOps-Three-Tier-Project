# Jenkins LTS with the Docker client and only the plugins this project needs
FROM jenkins/jenkins:lts-jdk21

USER root
COPY --from=docker:28-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:28-cli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/
USER jenkins

RUN jenkins-plugin-cli --plugins workflow-aggregator git credentials-binding plain-credentials pipeline-stage-view junit

# One executor keeps memory use low
RUN mkdir -p /usr/share/jenkins/ref/init.groovy.d && \
    echo 'jenkins.model.Jenkins.get().setNumExecutors(1)' \
    > /usr/share/jenkins/ref/init.groovy.d/executors.groovy
